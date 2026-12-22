# assistant-bot

Lets my Claude project send messages to my phone through Telegram. It is a connector (MCP server)
with one tool, `send_telegram(text)`, on Google Cloud Run.

```
Claude scheduled task ──(API key)──► assistant-bot ──► my Telegram chat, with an "Open chat" button
```

- It only writes to `CHAT_ID`, and the button always opens `CHAT_URL`. Claude can change neither.
- It receives nothing from Telegram. I answer in the Claude chat.
- It stores nothing.

## Tests

```commandline
uv run pytest
```

## Environment

| Variable    |                                                                           |
|-------------|---------------------------------------------------------------------------|
| `BOT_TOKEN` | from @BotFather (secret)                                                  |
| `API_KEY`   | Claude sends it with every request (secret)                               |
| `CHAT_ID`   | my Telegram user id: the same number as `admin_chat_id` in annoying_tasks |
| `CHAT_URL`  | address of the Claude project's main chat                                 |

## Set up

Its own Google Cloud project, so it shares nothing with annoying_tasks. Run everything from this
folder, in one terminal window.

1. Create the project (the id must be unique worldwide) and link billing, which Cloud Run requires:
   ```commandline
   PROJECT=<project id>
   gcloud projects create $PROJECT
   gcloud billing accounts list
   gcloud billing projects link $PROJECT --billing-account=<account id>
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com --project=$PROJECT
   ```
2. Copy the bot token from @BotFather, then store both secrets. The key is printed nowhere:
   ```commandline
   pbpaste | tr -d '\n' | gcloud secrets create bot-token --data-file=- --project=$PROJECT
   openssl rand -hex 32 | tr -d '\n' | gcloud secrets create api-key --data-file=- --project=$PROJECT
   ```
3. Let the app read the two secrets, and let Cloud Run build the image:
   ```commandline
   APP=assistant-bot@$PROJECT.iam.gserviceaccount.com
   BUILDER=$(gcloud projects describe $PROJECT --format='value(projectNumber)')-compute@developer.gserviceaccount.com
   gcloud iam service-accounts create assistant-bot --project=$PROJECT
   gcloud secrets add-iam-policy-binding bot-token --member=serviceAccount:$APP --role=roles/secretmanager.secretAccessor --project=$PROJECT
   gcloud secrets add-iam-policy-binding api-key --member=serviceAccount:$APP --role=roles/secretmanager.secretAccessor --project=$PROJECT
   gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$BUILDER --role=roles/run.builder
   ```
4. Deploy. The service is reachable by anyone, and refuses every request without the API key:
   ```commandline
   gcloud run deploy assistant-bot --source=. --project=$PROJECT --region=europe-west3 \
     --service-account=$APP --allow-unauthenticated --port=8000 --max-instances=1 \
     --set-secrets=BOT_TOKEN=bot-token:latest,API_KEY=api-key:latest \
     --set-env-vars=CHAT_ID=<my Telegram user id>,CHAT_URL=<chat address>
   ```
5. Send the bot `/start` in Telegram: bots can only write to people who started a chat with them.
6. In Claude, add a custom connector:
   - URL: the service URL from step 4, plus `/mcp`
   - sign-in: API key, sent as `Authorization: Bearer`
   - key: `gcloud secrets versions access latest --secret=api-key --project=$PROJECT | pbcopy`
7. Set the tool `send_telegram` to **Always allow**: scheduled tasks can't wait for an approval, and it can only write to me.

## Release a new version

```commandline
gcloud run deploy assistant-bot --source=. --project=<project id> --region=europe-west3
```
