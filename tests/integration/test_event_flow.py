"""The document flow: a PDF on the pdfs volume goes through extraction and indexing into Postgres."""

import httpx

from helpers import EXTRACTION_URL, ROOT, check_event, check_response, compose, make_event, new_document, publish

# the same small PDF the extraction unit tests read
SAMPLE_PDF = ROOT / "services" / "extraction" / "tests" / "fixtures" / "sample.pdf"


def test_fetched_pdf_is_extracted_and_indexed(listen, db, created_docs):
    doc = new_document("Integration Test Sample")
    path = f"/data/pdfs/{doc['doc_id']}.pdf"
    created_docs.append(doc["doc_id"])
    # ingestion mounts the pdfs volume read-write, so the PDF goes in through its container
    compose("cp", str(SAMPLE_PDF), f"ingestion:{path}")

    listener = listen("document.extracted", "chunks.indexed")
    fetched = make_event("DocumentFetched", {**doc, "path": path})
    check_event(fetched)
    publish(fetched, "document.fetched")

    def is_ours(event):
        return event["payload"]["doc_id"] == doc["doc_id"]

    extracted = listener.wait_for("DocumentExtracted", is_ours)
    indexed = listener.wait_for("ChunksIndexed", is_ours)

    for event in (extracted, indexed):
        check_event(event)
        assert event["correlationId"] == fetched["correlationId"]
    assert extracted["payload"]["url"] == doc["url"]
    assert extracted["payload"]["title"] == doc["title"]
    assert extracted["payload"]["pages"]

    rows = db.execute("SELECT title, url, page FROM chunks WHERE doc_id = %s", (doc["doc_id"],)).fetchall()
    assert len(rows) == indexed["payload"]["chunk_count"] > 0
    extracted_pages = {page["page"] for page in extracted["payload"]["pages"]}
    for title, url, page in rows:
        assert (title, url) == (doc["title"], doc["url"])
        assert page in extracted_pages

    response = httpx.get(f"{EXTRACTION_URL}/documents", timeout=10)
    assert response.status_code == 200
    check_response("documents", response.json())
    ours = [d for d in response.json() if d["doc_id"] == doc["doc_id"]]
    assert len(ours) == 1
    assert (ours[0]["title"], ours[0]["url"]) == (doc["title"], doc["url"])
    assert ours[0]["page_count"] == extracted["payload"]["page_count"]
