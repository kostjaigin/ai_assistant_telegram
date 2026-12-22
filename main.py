"""A connector for Claude with one tool: send a message to my Telegram chat."""

import hmac
import logging
import os
import re

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]  # the only chat this bot writes to
CHAT_URL = re.split("[?#]", os.environ["CHAT_URL"])[0]  # iPhones open it in the Claude app only without ? and #
API_KEY = os.environ["API_KEY"]  # Claude sends it with every request

mcp = MCPServer("Telegram")
logging.getLogger("httpx").setLevel(logging.WARNING)  # its info logs contain the URL, and so the bot token


@mcp.tool()
def send_telegram(text: str) -> str:
    """Send a message to the owner's phone. At most 4096 characters.

    Formatting is Telegram HTML: <b>, <i> and <a href="...">. No Markdown or other tags.
    Write &lt; &gt; and &amp; for < > and & in the text.
    """
    response = httpx.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", timeout=20, json={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},  # a preview would make Telegram open links from emails
        "reply_markup": {"inline_keyboard": [[{"text": "💬 Open chat", "url": CHAT_URL}]]},
    })
    if response.is_error:
        raise ToolError(f"Not sent: {response.json()['description']}")  # tells Claude what to fix
    return "Sent."


async def check_key(request, call_next):
    given = request.headers.get("Authorization", "")
    if not hmac.compare_digest(given.encode(), f"Bearer {API_KEY}".encode()):
        return Response(status_code=401)
    return await call_next(request)


# Stateless: Cloud Run may stop the instance between two requests.
app = mcp.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0")
app.add_middleware(BaseHTTPMiddleware, dispatch=check_key)
