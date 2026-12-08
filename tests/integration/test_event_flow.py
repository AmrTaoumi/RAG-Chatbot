"""The document flow: discovery finds a PDF on the stub MARP site, and it goes through the
fetcher, extraction and indexing into Postgres."""

import hashlib

import httpx

from helpers import EXTRACTION_URL, INGESTION_URL, STUB_MARP_URL, check_event, check_response

# the link text on the stub MARP page
TITLE = "Integration Test Regulations"


def test_discovered_pdf_is_fetched_extracted_and_indexed(listen, db, created_docs):
    listener = listen("document.discovered", "document.fetched", "document.extracted", "chunks.indexed")

    response = httpx.post(f"{INGESTION_URL}/discover", timeout=60)
    assert response.status_code == 200, response.text
    check_response("discover", response.json())
    # the stub page lists one PDF, with a link that is new on every run
    assert response.json()["published"] == 1

    discovered = listener.wait_for("DocumentDiscovered", lambda e: e["payload"]["url"].startswith(STUB_MARP_URL))
    url = discovered["payload"]["url"]
    doc_id = hashlib.md5(url.encode()).hexdigest()
    created_docs.append(doc_id)

    def is_ours(event):
        return event["payload"]["doc_id"] == doc_id

    fetched = listener.wait_for("DocumentFetched", is_ours)
    extracted = listener.wait_for("DocumentExtracted", is_ours)
    indexed = listener.wait_for("ChunksIndexed", is_ours)

    # every event of one document carries the correlationId discovery made for it
    for event in (discovered, fetched, extracted, indexed):
        check_event(event)
        assert event["correlationId"] == discovered["correlationId"]
    assert discovered["payload"]["title"] == TITLE
    assert fetched["payload"]["path"] == f"/data/pdfs/{doc_id}.pdf"
    assert (extracted["payload"]["url"], extracted["payload"]["title"]) == (url, TITLE)
    assert extracted["payload"]["pages"]

    rows = db.execute("SELECT title, url, page FROM chunks WHERE doc_id = %s", (doc_id,)).fetchall()
    assert len(rows) == indexed["payload"]["chunk_count"] > 0
    extracted_pages = {page["page"] for page in extracted["payload"]["pages"]}
    for title, chunk_url, page in rows:
        assert (title, chunk_url) == (TITLE, url)
        assert page in extracted_pages

    response = httpx.get(f"{EXTRACTION_URL}/documents", timeout=10)
    assert response.status_code == 200
    check_response("documents", response.json())
    ours = [d for d in response.json() if d["doc_id"] == doc_id]
    assert len(ours) == 1
    assert (ours[0]["title"], ours[0]["url"]) == (TITLE, url)
    assert ours[0]["page_count"] == extracted["payload"]["page_count"]
