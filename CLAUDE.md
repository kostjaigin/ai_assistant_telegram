# Notes for agents

A one-tool MCP connector, `send_telegram(text)`, that lets the owner's claude.ai project (morning
brief, evening wrap, Sunday review) send notifications to their Telegram, with an "Open chat"
button back to the project's main chat. Notifications only: replies happen in the Claude chat.
README.md has the full setup, step by step. Follow it to rebuild everything from scratch.

## Current deployment

The project id, addresses and service account are in `CLAUDE.local.md`, which is git-ignored.
gcloud's default project on the owner's Mac is a different one: always pass `--project`.

## Rules

- This repo is public. Never commit public addresses or deployment identifiers: service or connector
  URLs, cloud project ids or numbers, service accounts, chat ids or chat links. Use placeholders such
  as `<project id>`, and keep the real values in `CLAUDE.local.md`. Check the diff before each commit.
- Never print, log or commit the bot token or the API key. Pipe secrets (`| pbcopy`, `--data-file=-`).
- Keep it small: simple code, few lines, readability first. One tool only; don't add reading from
  Telegram, storage or other recipients without the owner asking.
- The owner deploys after reviewing; ask before deploying or changing the Cloud project.

## Pitfalls already met

- "chat not found" from Telegram: the owner hasn't sent the bot `/start`, or `CHAT_ID` is wrong.
- 401 from Google right after deploy, even with the right key: the public access setting takes a
  few minutes to spread. Retry before debugging.
- 403 from Google on every request: the 1 euro monthly budget was reached and `budget-stop.yaml` closed
  the service. Find out what spent it, then reopen it as in README.md, only if the owner agrees.
- `CHAT_URL` is cut at `?` or `#`: with those, the iPhone opens the browser instead of the Claude app.
- The project doesn't install on the owner's Intel Mac: `cryptography` has no wheel there. Don't pin an
  older version for it; the tests run on GitHub.
- The connector must be a claude.ai **custom connector** (URL + API key as `Authorization: Bearer`),
  not the official Telegram plugin, which is a Claude Code channel.

## Checks

1. Open a pull request for every change and wait for its tests on GitHub. Merge only if they pass;
   if not, stop and tell the owner. Deploy only from `master` with passing tests.
2. After a deploy: a request without the key gets 401; with the key, an MCP client lists only
   `send_telegram`, and calling it delivers a message that the owner confirms arrived.
