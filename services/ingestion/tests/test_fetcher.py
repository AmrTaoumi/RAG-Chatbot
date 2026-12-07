import hashlib
import json
import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock

import httpx
import psycopg
import pytest

import discovery
import fetcher

URL = "https://www.lancaster.ac.uk/media/Academic-Integrity-Regs.pdf"
DOC_ID = hashlib.md5(URL.encode()).hexdigest()
CORRELATION_ID = "7c9e6679-7425-40de-944b-e07fc1f90ae7"
UA = "TestBot/1.0"
PDF = b"%PDF-1.4 pretend pdf"
ROBOTS = "User-agent: *\nDisallow: /private/\n"
LAST_MODIFIED = "Tue, 15 Sep 2026 10:30:00 GMT"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(fetcher, "PDF_DIR", tmp_path)
    monkeypatch.setattr(fetcher, "robots_cache", {})
    monkeypatch.setattr(discovery, "polite_get", lambda client, url, delay: client.get(url))


@pytest.fixture
def conn():
    return MagicMock()


def site(pdf_status=200, pdf_body=PDF, robots_status=200, robots=ROBOTS, last_modified=LAST_MODIFIED):
    requests = []

    def respond(request):
        requests.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(robots_status, text=robots)
        headers = {"Last-Modified": last_modified} if last_modified else {}
        return httpx.Response(pdf_status, content=pdf_body, headers=headers)

    return httpx.Client(transport=httpx.MockTransport(respond)), requests


def discovered(url=URL, **payload):
    return json.dumps(
        {
            "eventType": "DocumentDiscovered",
            "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a61",
            "timestamp": "2026-10-20T12:00:00Z",
            "correlationId": CORRELATION_ID,
            "payload": {"url": url, "title": "Academic Integrity Regulations", **payload},
        }
    )


def test_downloads_the_pdf_and_builds_the_document_fetched_event(tmp_path, conn):
    client, _ = site()

    event = fetcher.handle_discovered(discovered(), client, UA, conn)

    assert (tmp_path / f"{DOC_ID}.pdf").read_bytes() == PDF
    assert event["eventType"] == "DocumentFetched"
    assert event["correlationId"] == CORRELATION_ID
    assert event["timestamp"].endswith("Z")
    assert uuid.UUID(event["eventId"]) != uuid.UUID("3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a61")
    assert event["payload"] == {
        "doc_id": DOC_ID,
        "url": URL,
        "title": "Academic Integrity Regulations",
        "path": str(tmp_path / f"{DOC_ID}.pdf"),
    }


def test_leaves_no_partial_file_behind(tmp_path, conn):
    client, _ = site()
    fetcher.handle_discovered(discovered(), client, UA, conn)
    assert [p.name for p in tmp_path.iterdir()] == [f"{DOC_ID}.pdf"]


def test_a_file_already_on_the_volume_is_not_downloaded_again(tmp_path, conn):
    (tmp_path / f"{DOC_ID}.pdf").write_bytes(b"%PDF-1.4 earlier")
    client, requests = site()

    event = fetcher.handle_discovered(discovered(), client, UA, conn)

    assert requests == []
    assert event["payload"]["doc_id"] == DOC_ID
    assert (tmp_path / f"{DOC_ID}.pdf").read_bytes() == b"%PDF-1.4 earlier"
    conn.execute.assert_not_called()


def test_saves_the_last_modified_date_and_the_fetch_time(conn):
    client, _ = site()

    fetcher.handle_discovered(discovered(), client, UA, conn)

    sql, params = conn.execute.call_args.args
    assert "INSERT INTO discovered_documents (url, last_modified, fetched_at)" in sql
    assert "now()" in sql
    assert "ON CONFLICT (url) DO UPDATE" in sql
    assert params == (URL, datetime(2026, 9, 15, 10, 30, tzinfo=timezone.utc))


@pytest.mark.parametrize("header", [None, "", "yesterday", "Tue, 99 Sep 2026 10:30:00 GMT"])
def test_a_missing_or_bad_last_modified_saves_no_date_but_still_fetches(tmp_path, conn, header):
    client, _ = site(last_modified=header)

    fetcher.handle_discovered(discovered(), client, UA, conn)

    assert conn.execute.call_args.args[1] == (URL, None)
    assert (tmp_path / f"{DOC_ID}.pdf").read_bytes() == PDF


def test_a_last_modified_without_a_zone_is_read_as_utc():
    assert fetcher.parse_http_date("Tue, 15 Sep 2026 10:30:00 -0000") == datetime(
        2026, 9, 15, 10, 30, tzinfo=timezone.utc
    )


def test_a_failed_save_leaves_no_file_so_the_retry_downloads_again(tmp_path, conn):
    conn.execute.side_effect = psycopg.OperationalError("database down")
    client, _ = site()

    with pytest.raises(psycopg.OperationalError):
        fetcher.handle_discovered(discovered(), client, UA, conn)

    assert list(tmp_path.iterdir()) == []


def test_robots_txt_is_fetched_once_per_site(conn):
    client, requests = site()
    fetcher.handle_discovered(discovered(), client, UA, conn)
    fetcher.handle_discovered(discovered(url=URL.replace("Regs", "Other")), client, UA, conn)
    assert requests.count("https://www.lancaster.ac.uk/robots.txt") == 1


def test_uses_the_crawl_delay_from_robots_txt(monkeypatch, conn):
    delays = []
    monkeypatch.setattr(
        discovery, "polite_get", lambda client, url, delay: delays.append(delay) or client.get(url)
    )
    client, _ = site(robots="User-agent: *\nCrawl-delay: 9\n")
    fetcher.handle_discovered(discovered(), client, UA, conn)
    assert delays[-1] == 9


@pytest.mark.parametrize(
    "body",
    [
        "not json",
        json.dumps({"eventType": "DocumentDiscovered"}),
        json.dumps({"eventType": "DocumentFetched", "correlationId": "c", "payload": {}}),
        discovered(url=""),
        discovered(title=None),
        discovered(url="ftp://x.example/a.pdf"),
        discovered(url="file:///etc/passwd"),
    ],
)
def test_bad_messages_are_unreadable(tmp_path, body, conn):
    client, requests = site()
    with pytest.raises(fetcher.Unreadable):
        fetcher.handle_discovered(body, client, UA, conn)
    assert requests == []
    assert list(tmp_path.iterdir()) == []
    conn.execute.assert_not_called()


def test_robots_txt_disallowing_the_url_is_unreadable(tmp_path, conn):
    client, _ = site(robots="User-agent: *\nDisallow: /media/\n")
    with pytest.raises(fetcher.Unreadable, match="robots.txt disallows"):
        fetcher.handle_discovered(discovered(), client, UA, conn)
    assert list(tmp_path.iterdir()) == []
    conn.execute.assert_not_called()


@pytest.mark.parametrize("status", [403, 404, 410])
def test_a_final_4xx_is_unreadable(tmp_path, status, conn):
    client, _ = site(pdf_status=status)
    with pytest.raises(fetcher.Unreadable, match=str(status)):
        fetcher.handle_discovered(discovered(), client, UA, conn)
    assert list(tmp_path.iterdir()) == []
    conn.execute.assert_not_called()


def test_a_page_that_is_not_a_pdf_is_unreadable(tmp_path, conn):
    client, _ = site(pdf_body=b"<html>Sorry, not found</html>")
    with pytest.raises(fetcher.Unreadable, match="not a PDF"):
        fetcher.handle_discovered(discovered(), client, UA, conn)
    assert list(tmp_path.iterdir()) == []
    conn.execute.assert_not_called()


@pytest.mark.parametrize("status", [408, 429, 500, 503])
def test_a_temporary_failure_is_not_unreadable(tmp_path, status, conn):
    client, _ = site(pdf_status=status)
    with pytest.raises(httpx.HTTPStatusError):
        fetcher.handle_discovered(discovered(), client, UA, conn)
    assert list(tmp_path.iterdir()) == []
    conn.execute.assert_not_called()


def test_a_network_error_is_not_unreadable(conn):
    def refuse(request):
        raise httpx.ConnectError("refused")

    client = httpx.Client(transport=httpx.MockTransport(refuse))
    with pytest.raises(httpx.ConnectError):
        fetcher.handle_discovered(discovered(), client, UA, conn)


def test_the_error_names_the_document_and_correlation_id(conn):
    client, _ = site(pdf_status=404)
    with pytest.raises(fetcher.Unreadable) as error:
        fetcher.handle_discovered(discovered(), client, UA, conn)
    assert f"doc_id={DOC_ID} correlationId={CORRELATION_ID}" in str(error.value)
