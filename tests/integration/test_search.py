"""Retrieval: /search on known chunks returns the matching one first."""

import uuid

import httpx

from helpers import RETRIEVAL_URL, check_event, check_response

# one short page per topic, so each page is one chunk ({doc_id}-p{page}-c0); made-up topics,
# so nothing else in the database comes close
PAGES = [
    {
        "page": 1,
        "text": "The lunar beekeeping society keeps its hives on the roof of the north library. "
        "Members collect the honey twice a year, in June and in September.",
    },
    {
        "page": 2,
        "text": "A student who wants to borrow a canoe from the river club must pass a swimming test "
        "and sign the safety register before every trip.",
    },
    {
        "page": 3,
        "text": "The observatory opens to visitors on clear Friday evenings. "
        "Telescope sessions last forty minutes and must be booked a week ahead.",
    },
]
QUESTION = "What must I do before I can borrow a canoe from the river club?"


def test_search_returns_the_matching_chunk_first(index_pages, listen):
    doc = index_pages("Campus Clubs Handbook (integration test)", PAGES)
    listener = listen("retrieval.completed")
    correlation_id = str(uuid.uuid4())

    response = httpx.get(
        f"{RETRIEVAL_URL}/search",
        params={"q": QUESTION, "k": 3},
        headers={"X-Correlation-ID": correlation_id},
        timeout=30,
    )

    assert response.status_code == 200
    body = response.json()
    check_response("search", body)
    assert body["query"] == QUESTION
    top = body["results"][0]
    assert top["chunk_id"] == f"{doc['doc_id']}-p2-c0"
    assert (top["title"], top["url"], top["page"]) == (doc["title"], doc["url"], 2)
    assert "canoe" in top["text"]

    # retrieval uses the X-Correlation-ID it was given
    event = listener.wait_for("RetrievalCompleted", lambda e: e["correlationId"] == correlation_id)
    check_event(event)
    assert event["payload"]["query"] == QUESTION
    assert event["payload"]["k"] == 3
    assert event["payload"]["results"][0]["chunk_id"] == top["chunk_id"]
