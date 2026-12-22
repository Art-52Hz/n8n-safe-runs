# n8n Safe Runs

Three free n8n workflows for the problems that hurt most once automations run for clients:

1. **A key expires and nobody notices.** Get one email before a token or API key runs out, and one when an API starts refusing your key.
2. **A webhook fires twice, or you retry a failed run.** The same order, invoice or CRM contact is created only once, and a run that failed can still be retried.
3. **The AI node returns "almost JSON".** Code fences, a chatty sentence, a trailing comma or `"24.50"` instead of `24.5` are repaired or caught before the next node breaks.

Tested on self-hosted n8n 2.50.11 on December 22, 2026: 15 checks with real runs, a local test mailbox and a fake API that returns 200, 401 and 500 on demand. The test script is in `test/e2e.py`.

Free. No account, no tracking: JSON files you import into your own n8n. Background and screenshots: https://aiprofreelancer.com/tools/n8n-safe-runs/

![No duplicates on retry, in the n8n editor](images/02-no-duplicates.png)

## What's inside

| File | What it does |
|---|---|
| `workflows/01-key-expiry-and-api-check.json` | Every morning. **Top branch:** you list keys with their expiry date; it emails 14, 7 and 1 day before and once after expiry. **Bottom branch:** calls cheap read-only API URLs with your credential; a 401/403 means the key was refused. One email per change, and one when it works again. |
| `workflows/02-no-duplicates-on-retry.json` | Webhook > **Check run key** > your create steps > **Mark as done**. The key is built from fields you choose (for example email + order ID, ignoring case and spaces). It is saved only after your create steps succeed, so a failed run is not blocked when you retry it. |
| `workflows/03-ai-json-check.json` | Put **Check AI JSON** after any AI node and list the fields you need with their types. Small format slips are repaired and listed in `fixes`. Real problems go to the false branch with a plain list, and **Build retry message** writes a follow-up for the model (at most twice). Comes with four sample replies so you can try it without an AI key. |

## Setup

1. **Import** the JSON files (Workflows > Import from File).
2. **Edit the CONFIG block** at the top of each Code node. It is short and commented.
3. **Workflow 1:** pick your SMTP credential in both email nodes, and the API's credential in **Call API**. Different APIs need different credentials: duplicate the bottom branch for each.
4. **Workflow 2:** replace **Create the record (replace me)** with your own steps and keep **Mark as done** at the end.
5. **Workflow 3:** replace **Sample AI replies** with your AI node and wire **Send back to your AI node** to it if you want automatic retries.
6. **Publish.** Reminders and run keys are stored in the workflow's static data, which n8n saves only for published (production) runs, not for test runs in the editor.

## Limits to know about

- Workflow 1 does not read expiry dates from n8n: n8n does not expose them. You type them once in CONFIG. Many tokens have no date at all; the API check covers those.
- Workflow 2 remembers keys inside n8n for 30 days (change `KEEP_DAYS`). Two identical requests that arrive in the same second, before the first run finishes, can both pass. For payments, also use the provider's own idempotency key.
- Workflow 3 checks field names and types, not whether the content is true.

## Pairs well with

[n8n Watchdog](https://github.com/Art-52Hz/n8n-watchdog): free error alerts, a heartbeat check for workflows that silently stop, and a daily report.

## License

Free to use on your own and your clients' n8n instances, and free to change. Please link to https://aiprofreelancer.com/tools/n8n-safe-runs/ instead of re-uploading or selling the files.

## Questions and bugs

Open an issue with your n8n version and the error text. Remove API keys and client data first.

## Also from us

We make [AI Pro Freelancer](https://aiprofreelancer.com/), and sell one n8n product: the [Freelancer Client Pack](https://aiprofreelancer.com/store/) ($19), with client intake, HTML quotes and invoice reminders, built with the same patterns.
