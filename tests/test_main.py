import logging
import os
import sys
from pathlib import Path

import httpx
import pytest

os.environ.update(BOT_TOKEN="123:TEST-TOKEN", CHAT_ID="42", API_KEY="test-key",
                  CHAT_URL="https://claude.ai/project/abc?tab=chat#top")
sys.path.insert(0, str(Path(__file__).parent.parent))

from starlette.testclient import TestClient  # noqa: E402

import main  # noqa: E402

KEY = {"Authorization": "Bearer test-key"}


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app, base_url="https://bot.example.com") as client:
        yield client


@pytest.fixture
def telegram(monkeypatch):
    """Stands in for Telegram: keeps what was sent and answers with `telegram.reply`."""
    class Telegram:
        sent = []
        reply = httpx.Response(200, json={"ok": True})

    def post(url, json, timeout):
        fake.sent.append(json)
        return fake.reply

    fake = Telegram()
    fake.sent = []
    monkeypatch.setattr(main.httpx, "post", post)
    return fake


def call(client, method, params, headers=KEY):
    return client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                       headers={"Accept": "application/json, text/event-stream", **headers})


def send(client, **arguments):
    return call(client, "tools/call", {"name": "send_telegram", "arguments": arguments}).json()["result"]


def test_message_goes_to_my_chat_with_a_button(client, telegram):
    assert send(client, text="Hello")["content"][0]["text"] == "Sent."
    [message] = telegram.sent
    assert (message["chat_id"], message["text"]) == ("42", "Hello")
    assert message["reply_markup"]["inline_keyboard"][0][0]["url"] == "https://claude.ai/project/abc"


def test_claude_cannot_choose_the_chat(client, telegram):
    send(client, text="Hello", chat_id="666")
    assert all(message["chat_id"] == "42" for message in telegram.sent)


def test_claude_learns_why_telegram_refused(client, telegram):
    telegram.reply = httpx.Response(400, json={"ok": False, "description": "message is too long"})
    result = send(client, text="Hello")
    assert result["isError"] and "message is too long" in result["content"][0]["text"]


def test_only_one_tool(client):
    tools = call(client, "tools/list", {}).json()["result"]["tools"]
    assert [tool["name"] for tool in tools] == ["send_telegram"]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "test-key"}])
def test_requests_without_the_key_are_refused(client, telegram, headers):
    assert call(client, "tools/list", {}, headers).status_code == 401


def test_the_token_is_not_logged():
    assert not logging.getLogger("httpx").isEnabledFor(logging.INFO)
