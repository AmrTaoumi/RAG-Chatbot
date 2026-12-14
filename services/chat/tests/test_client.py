import httpx
import pytest

import client

# ask() counts each attempt in the LLM budget, so it needs the fake limits table
pytestmark = pytest.mark.usefixtures("limits_db")


def capture_body(monkeypatch):
    """Replace httpx.post with a fake that records the request body and returns one answer."""
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent.update(json)
        return httpx.Response(200, json={"choices": [{"message": {"content": "Zero marks [1]."}}]})

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(client.httpx, "post", fake_post)
    return sent


def test_ask_sends_no_reasoning_setting_by_default(monkeypatch):
    monkeypatch.delenv("OPENROUTER_REASONING_EFFORT", raising=False)
    sent = capture_body(monkeypatch)

    client.ask([{"role": "user", "content": "q"}])

    assert "reasoning" not in sent


def test_ask_sends_reasoning_effort_from_the_environment(monkeypatch):
    monkeypatch.setenv("OPENROUTER_REASONING_EFFORT", "high")
    sent = capture_body(monkeypatch)

    client.ask([{"role": "user", "content": "q"}])

    assert sent["reasoning"] == {"effort": "high"}
