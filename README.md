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

GitHub runs them on every pull request and every push to `master`. Changes go through a pull request,
and are merged and deployed only when the tests pass.

## Environment

| Variable    |                                                                           |
|-------------|---------------------------------------------------------------------------|
| `BOT_TOKEN` | from @BotFather (secret)                                                  |
| `API_KEY`   | Claude sends it with every request (secret)                               |
| `CHAT_ID`   | my Telegram user id                                                      |
| `CHAT_URL`  | address of the Claude project's main chat                                 |

## Set up

It gets its own Google Cloud project. Run everything from this folder, in one terminal window.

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

## Budget: 1 euro a month

At 50% and 100% of 1 euro, Google emails me. At 100%, the workflow in `budget-stop.yaml` also closes
the service to the public: Google then refuses every request, and Claude can't send messages. Costs
reach the budget some hours late, so the bill can end slightly above 1 euro.

Set up, with `$PROJECT` from above:

```commandline
STOP=budget-stop@$PROJECT.iam.gserviceaccount.com
gcloud services enable workflows.googleapis.com workflowexecutions.googleapis.com eventarc.googleapis.com billingbudgets.googleapis.com --project=$PROJECT
gcloud pubsub topics create budget --project=$PROJECT
gcloud iam service-accounts create budget-stop --project=$PROJECT
gcloud iam roles create budgetStop --permissions=run.services.setIamPolicy --project=$PROJECT
gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$STOP --role=projects/$PROJECT/roles/budgetStop
gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$STOP --role=roles/workflows.invoker
gcloud workflows deploy budget-stop --source=budget-stop.yaml --location=europe-west3 --service-account=$STOP --project=$PROJECT
gcloud eventarc triggers create budget-stop --location=europe-west3 --project=$PROJECT \
  --destination-workflow=budget-stop --destination-workflow-location=europe-west3 \
  --event-filters=type=google.cloud.pubsub.topic.v1.messagePublished \
  --transport-topic=projects/$PROJECT/topics/budget --service-account=$STOP
gcloud billing budgets create --billing-account=<account id> --billing-project=$PROJECT \
  --display-name="assistant-bot 1 EUR" --budget-amount=1EUR --filter-projects=projects/$PROJECT \
  --threshold-rule=percent=0.5 --threshold-rule=percent=1.0 \
  --notifications-rule-pubsub-topic=projects/$PROJECT/topics/budget
```

It stays closed until I open it again. In the same month, raise the budget first, or it closes again:

```commandline
gcloud run services add-iam-policy-binding assistant-bot --member=allUsers --role=roles/run.invoker --project=<project id> --region=europe-west3
```

## Release a new version

```commandline
gcloud run deploy assistant-bot --source=. --project=<project id> --region=europe-west3
```

## Updates

Once a month, Dependabot opens a pull request with the package updates; security fixes come separately.
GitHub emails me about them, and my Claude project's regular briefs look out for those emails and remind me.

If its tests pass, merge it, run `git pull`, and release a new version as above: merging alone doesn't
change the running service. Then check that the next Telegram message arrives.
