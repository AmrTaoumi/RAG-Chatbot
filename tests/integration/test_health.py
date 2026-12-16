"""Every service answers GET /health as the contract says."""

import httpx
import pytest

from helpers import AUTH_URL, CHAT_URL, EXTRACTION_URL, INDEXING_URL, INGESTION_URL, RETRIEVAL_URL, check_response


@pytest.mark.parametrize("url", [INGESTION_URL, INDEXING_URL, RETRIEVAL_URL, CHAT_URL, EXTRACTION_URL, AUTH_URL])
def test_health(url):
    response = httpx.get(f"{url}/health", timeout=10)
    assert response.status_code == 200
    check_response("health", response.json())


@pytest.mark.parametrize("url", [INGESTION_URL, EXTRACTION_URL, INDEXING_URL, CHAT_URL])
def test_health_shows_the_consumer_connected(url):
    response = httpx.get(f"{url}/health", timeout=10)
    assert response.json()["database"] == "ok"
    assert response.json()["consumer"] == "connected"
