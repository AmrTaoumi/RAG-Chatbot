"""Fixtures for the integration tests.

Each test makes its own documents and user with new IDs, so no test needs another test's data
and the order doesn't matter. What a test adds to the database and the pdfs volume is removed
afterwards, so the tests can run again on the same stack.
"""

import uuid

import httpx
import psycopg
import pytest

from helpers import AUTH_URL, DATABASE_URL, EventListener, compose, make_event, new_document, publish


@pytest.fixture
def db():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        yield conn


@pytest.fixture
def listen():
    listeners = []

    def start(*routing_keys):
        listener = EventListener(routing_keys)
        listeners.append(listener)
        return listener

    yield start
    for listener in listeners:
        listener.close()


@pytest.fixture
def created_docs(db):
    # tests add the doc_ids they create; their rows and PDF files are removed afterwards
    doc_ids = []
    yield doc_ids
    if doc_ids:
        db.execute("DELETE FROM chunks WHERE doc_id = ANY(%s)", (doc_ids,))
        db.execute("DELETE FROM documents WHERE doc_id = ANY(%s)", (doc_ids,))
        # discovered_documents is keyed by URL, and doc_id is the MD5 of the URL
        db.execute("DELETE FROM discovered_documents WHERE md5(url) = ANY(%s)", (doc_ids,))
        compose("exec", "-T", "ingestion", "rm", "-f", *[f"/data/pdfs/{doc_id}.pdf" for doc_id in doc_ids])


@pytest.fixture
def empty_cache(db):
    # the cache is shared, so a question from an earlier test or run would be answered from it
    db.execute("DELETE FROM semantic_cache")


@pytest.fixture
def index_pages(listen, created_docs):
    """Indexes pages with known text by publishing DocumentExtracted, as extraction would."""

    def index(title, pages):
        doc = new_document(title)
        listener = listen("chunks.indexed")
        payload = {**doc, "page_count": max(page["page"] for page in pages), "pages": pages}
        created_docs.append(doc["doc_id"])
        publish(make_event("DocumentExtracted", payload), "document.extracted")
        listener.wait_for("ChunksIndexed", lambda event: event["payload"]["doc_id"] == doc["doc_id"])
        return doc

    return index


def new_user():
    """A new account, logged in."""
    credentials = {"email": f"it-{uuid.uuid4().hex[:12]}@example.com", "password": "integration-test"}
    response = httpx.post(f"{AUTH_URL}/auth/register", json=credentials, timeout=10)
    assert response.status_code == 201, response.text
    user_id = response.json()["user_id"]
    response = httpx.post(f"{AUTH_URL}/auth/login", json=credentials, timeout=10)
    assert response.status_code == 200, response.text
    return {"user_id": user_id, "access_token": response.json()["access_token"]}


@pytest.fixture
def user():
    return new_user()


@pytest.fixture
def other_user():
    """A second account, to check that one user can't reach another user's data."""
    return new_user()
