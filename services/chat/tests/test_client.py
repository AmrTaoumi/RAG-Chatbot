import httpx
import pytest

import client


def capture_body(monkeypatch):
    """Replace httpx.post with a fake that records the request body and returns one answer."""
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent.update(json)
        return httpx.Response(200, json={"choices": [{"message": {"content": "Zero marks [1]."}}]})

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(client.httpx, "post", fake_post)
    return sent


def test_ask_sends_no_reasoning_setting_by_default(monkeypatch, limits_db):
    monkeypatch.delenv("OPENROUTER_REASONING_EFFORT", raising=False)
    sent = capture_body(monkeypatch)

    client.ask([{"role": "user", "content": "q"}])

    assert "reasoning" not in sent


def test_ask_sends_reasoning_effort_from_the_environment(monkeypatch, limits_db):
    monkeypatch.setenv("OPENROUTER_REASONING_EFFORT", "high")
    sent = capture_body(monkeypatch)

    client.ask([{"role": "user", "content": "q"}])

    assert sent["reasoning"] == {"effort": "high"}


def reply_with(monkeypatch, response):
    """Replace httpx.post with a fake that always returns the given response."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(client.httpx, "post", lambda url, headers, json, timeout: response)


@pytest.mark.parametrize(
    "body",
    [
        {"error": {"message": "upstream provider failed"}},
        {"choices": []},
        {"choices": [{}]},
        {"choices": [{"message": None}]},
        {"choices": None},
    ],
)
def test_ask_raises_runtime_error_on_a_malformed_200(monkeypatch, limits_db, body):
    reply_with(monkeypatch, httpx.Response(200, json=body))

    with pytest.raises(RuntimeError, match="malformed"):
        client.ask([{"role": "user", "content": "q"}])


def test_ask_raises_runtime_error_when_a_200_is_not_json(monkeypatch, limits_db):
    reply_with(monkeypatch, httpx.Response(200, text="<html>gateway error</html>"))

    with pytest.raises(RuntimeError, match="malformed"):
        client.ask([{"role": "user", "content": "q"}])
