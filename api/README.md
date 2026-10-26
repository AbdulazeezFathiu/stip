# Stip backend

The working product behind stiphq.com: revision requests come in by email (or the site's form, or the dashboard), identifiers are removed, Claude drafts a reply, a value check runs, the agency's reviewer checks and approves it (or escalates it to a person), and the draft goes back to the appraiser by email with the identifiers restored. Request text is deleted within 7 days of sending the draft.

Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Postgres (SQLite in development). It is a **mountable package**: production runs it inside the shared host (one Render web service in Frankfurt for every product), with every route under `/stip` and every table in the Postgres schema `stip`.

```
email (Postmark inbound) ─┐
site form (/api/intake)  ─┼─> intake ─> redact ─> entitlement ─> draft (Claude, redacted text only)
dashboard paste          ─┘     │         │            │                │
                                │   mapping stored     │         value guard ─> review queue (review | blocked)
                          receipt email          free / member / hold              │
                                                                     admin edits + approves (guard must pass)
                                                                                   │
                                                restore identifiers ─> draft-ready email ─> 7-day clock ─> retention job deletes
```

## Run it locally

```bash
cd api
uv sync                                     # Python 3.12, dependencies from uv.lock
cp .env.example .env                        # defaults are offline: stub model, .eml outbox, SQLite
uv run uvicorn app:app --reload --port 8000 # standalone app that mounts stip.router
uv run python scripts/simulate_inbound.py   # posts the five demo samples as Postmark inbound emails
uv run python scripts/e2e_offline.py        # the whole flow in one process, with a readable report
uv run pytest                               # 83 tests, no network
TEST_DATABASE_URL=postgresql://user@host/db uv run pytest   # the same suite on Postgres
```

Outbound mail lands in `api/outbox/*.eml` (open them in any mail app). Sign in at the site's `/login`: the link is in the newest `*-magic_link.eml`. The account whose email is in `STIP_ADMIN_EMAILS` gets the review queue at `/admin`.

The web app talks to the API through the site's own origin: run `web/` with `STIP_API_ORIGIN=http://127.0.0.1:8000` and it rewrites `/api/*` to `/stip/*` here. `web/scripts/app-e2e.mjs` drives the whole app in a browser (see `web/README.md`).

Nothing here sends email, calls Anthropic or Stripe, or creates accounts unless you set `STIP_EMAIL_BACKEND=postmark`, `STIP_AI_BACKEND=anthropic` and the Stripe keys.

## Mounting in the shared host

```python
import stip

app.include_router(stip.router)    # every route is under /stip, including the two webhooks

# in the host's lifespan
stip.startup()                     # logging, config check (raises in production if settings are missing)
stip.shutdown()

# the host's cron job (every 15 minutes or more often)
stip.jobs.run_retention()          # the 7-day deletion only
stip.jobs.run_jobs()               # retention, then retries of failed drafts (recommended)
```

- **Database.** Tables live in schema `stip` (`MetaData(schema="stip")`). Migrations: `cd api && uv run alembic upgrade head`. Alembic creates the schema if needed and keeps its own version table, `stip.alembic_version`, so Stip migrates independently of the other products (verified beside another product's schema and `public.alembic_version`). On SQLite the schema is mapped away and `startup()` creates the tables.
- **Email templates** are bundled in `stip/emails/` (exact copies of `web/emails/`; a test keeps them identical while the code lives in the kit).
- **Cookies.** `SESSION_SECRET` is shared across products, so every signature is salted `stip:`; a sibling product's cookie can't pass as a Stip session (tested).
- **Rate limits** are in-process. With one web instance that is enough; with more, add a shared limiter.
- `Dockerfile` here builds a standalone image (for local use). The shared host builds its own.

## Endpoints to register

| What | URL | Notes |
|---|---|---|
| Stripe webhook | `https://<host>/stip/stripe/webhook` | Events: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.payment_failed`. Its signing secret goes in `STIP_STRIPE_WEBHOOK_SECRET`. The account is shared with Cull, Board, Wend and Tab: events for other products are recognised and ignored. |
| Postmark inbound webhook | `https://<host>/stip/inbound/postmark?token=<STIP_INBOUND_WEBHOOK_TOKEN>` | Optional basic auth on top (`STIP_INBOUND_BASIC_USER` / `_PASSWORD`). 10 MB limit, 60 a minute, 20 an hour per sender. |
| Health | `https://<host>/stip/healthz` | Checks the database. |
| Site form | Set the site's `NEXT_PUBLIC_INTAKE_ENDPOINT=https://stiphq.com/api/intake/form` | Same origin through the rewrite. Leave it empty to keep the mailto form; mailto requests arrive at drafts@ and go through the same pipeline. |

## Deploy (shared host on Render, Frankfurt)

Nothing has been deployed. The host repo, its `render.yaml`, the web service, the Postgres database and the cron job are created in a separate step. For Stip, that step needs:

1. Copy `api/stip/`, `api/alembic/`, `api/alembic.ini` and the dependencies from `api/pyproject.toml` into the host. Mount `stip.router`, call `stip.startup()` / `stip.shutdown()` in the lifespan, and run `alembic upgrade head` (from Stip's alembic config) on deploy.
2. Cron, every 15 minutes: `python -c "import stip; stip.jobs.run_jobs()"`.
3. Set the shared variables and every `STIP_` variable above on the service (secrets as secrets, never committed). `APP_ENV=production`, `STIP_AI_BACKEND=anthropic`, `STIP_EMAIL_BACKEND=postmark`.
4. **Postmark:** an inbound stream with the webhook URL above; MX for `in.stiphq.com` pointing at `inbound.postmarkapp.com`; a forwarding rule from `drafts@stiphq.com` to `drafts@in.stiphq.com`; a sender signature or verified domain for the From address (SPF, DKIM, Return-Path); message retention as short as the plan allows (see Gaps).
5. **Stripe:** the webhook endpoint and events above, its signing secret, a restricted API key, and the customer portal turned on with cancel at period end.
6. **Site:** on Vercel, `STIP_API_ORIGIN=https://<host>` and, to switch the free-draft form from mailto to the pipeline, `NEXT_PUBLIC_INTAKE_ENDPOINT=https://stiphq.com/api/intake/form`.
7. Sign in at `https://stiphq.com/login` with the admin address, send one request to your own forwarding address, approve it, and check the email.

## Every environment variable

Shared with the other products (no prefix): `DATABASE_URL`, `SESSION_SECRET`, `ANTHROPIC_API_KEY`, `POSTMARK_SERVER_TOKEN`, and `APP_ENV` / `LOG_LEVEL` (also accepted as `STIP_APP_ENV` / `STIP_LOG_LEVEL`). Everything else is `STIP_`. `.env.example` has the same list with defaults.

| Variable | Default | What |
|---|---|---|
| `APP_ENV` | development | `production` turns on secure cookies, hides API docs and refuses to start with missing settings |
| `DATABASE_URL` | SQLite file | Shared Postgres (`postgres://` and `postgresql://` both work) |
| `SESSION_SECRET` | dev value | 32+ random chars. Signs session cookies and email links |
| `ANTHROPIC_API_KEY` | | Read only with `STIP_AI_BACKEND=anthropic` |
| `POSTMARK_SERVER_TOKEN` | | Read only with `STIP_EMAIL_BACKEND=postmark` |
| `STIP_SITE_URL` | http://localhost:3000 | `https://stiphq.com`. Sign-in links and email buttons point here |
| `STIP_ADMIN_EMAILS` | | Comma list. These addresses get the admin role at sign-in |
| `STIP_FOUNDER_NAME` | Stip | Shown in emails ("checked line by line by ...") |
| `STIP_BUSINESS_ADDRESS` | | Postal address in every email footer (CAN-SPAM) |
| `STIP_REPLY_EMAIL` | drafts@stiphq.com | Reply-To on every email; also routed into the pipeline |
| `STIP_FROM_EMAIL` | Stip <drafts@stiphq.com> | From header (a verified Postmark sender signature) |
| `STIP_INBOUND_DOMAIN` | in.stiphq.com | Personal addresses are `<name>-<3 chars>@` this domain |
| `STIP_SHARED_INTAKE_LOCALPARTS` | drafts | Local parts that mean "the site's reply inbox": the sender's account is found or created |
| `STIP_INBOUND_WEBHOOK_TOKEN` | dev value | 24+ random chars, in the webhook URL |
| `STIP_INBOUND_BASIC_USER`, `STIP_INBOUND_BASIC_PASSWORD` | | Optional basic auth on the inbound webhook |
| `STIP_INBOUND_MAX_BYTES` | 10485760 | Larger inbound posts get 413 |
| `STIP_INBOUND_RATE_PER_MINUTE`, `STIP_INBOUND_RATE_PER_SENDER_HOUR` | 60, 20 | Inbound rate limits |
| `STIP_EMAIL_BACKEND` | file | `file` writes .eml files and never sends; `postmark` or `resend` sends. Inbound is always Postmark (in.stiphq.com) |
| `STIP_RESEND_API_KEY` | | Read only with `STIP_EMAIL_BACKEND=resend` (`RESEND_API_KEY` also accepted) |
| `STIP_REVIEW_ALERT_TO` | (nobody) | Who gets the "drafts to review" email (stip/review_alerts.py, no AI). Empty or `none` = no emails: the agency's reviewer picks drafts up itself. `STIP_ADMIN_EMAILS` only grants `/admin` access and is never emailed |
| `STIP_AGENCY_TOKEN` | | Bearer for `/stip/agency/review/*` (the agency's reviewer); the hub's `SELLER_STIP_AGENCY_TOKEN` holds the same value. Empty = that API is off |
| `STIP_AGENCY_REVIEW_DAILY_CAP` | 30 | Reviewer decisions per UTC day; at the cap the queue reads empty |
| `STIP_REVIEW_MODEL`, `STIP_REVIEW_EFFORT`, `STIP_REVIEW_MAX_TOKENS` | claude-sonnet-5-5, low, 6000 | The review check (stip/ai/review.py, prompt review-v1): one call per draft on Stip's own key, redacted text only |
| `STIP_REVIEW_FALLBACK_MINUTES` | 75 | Hands-off fallback (stip/review_fallback.py): with no decision this long before a draft is due, Stip runs the check itself and applies approve or edit, or holds it (delayed email; escalation in Wren's brief). 0 = off |
| `STIP_AI_REVIEW_DAILY_CAP`, `STIP_REVIEW_CHECKS_PER_REQUEST` | 30, 2 | Review calls per UTC day (apart from the 30 drafting calls), and per draft |
| `STIP_REVIEW_ALERT_TZ` | Africa/Lagos | Time zone for the times in that email (CT is shown too) |
| `STIP_REVIEW_ALERT_BATCH_MINUTES`, `STIP_REVIEW_REMINDER_MINUTES`, `STIP_REVIEW_ALERT_INTERVAL_SECONDS` | 10, 90, 60 | Requests within 10 min of the last alert share one email; one reminder 90 min before the 2 pm CT cutoff if anything is unreviewed; checked every 60 s by the in-process scheduler |
| `STIP_EMAIL_OUTBOX_DIR` | api/outbox | For `file` |
| `STIP_EMAIL_TEMPLATES_DIR` | stip/emails | The kit's HTML templates |
| `STIP_POSTMARK_MESSAGE_STREAM` | outbound | Transactional stream |
| `STIP_AI_BACKEND` | stub | `anthropic` in production; `stub` drafts offline and is what tests use |
| `STIP_DRAFT_MODEL` | claude-sonnet-5-5 | Drafting model |
| `STIP_ANTHROPIC_API_KEY` | | Stip's own key; read before the shared `ANTHROPIC_API_KEY`, so no other product on the host spends it |
| `STIP_DRAFT_MODEL`, `STIP_AI_EFFORT` | claude-sonnet-5-5, medium | Model and effort per draft |
| `STIP_AI_TIMEOUT_SECONDS`, `STIP_AI_MAX_RETRIES`, `STIP_AI_MAX_TOKENS` | 120, 2, 8000 | Per-call timeout, SDK retries (with backoff), output cap |
| `STIP_AI_DAILY_CAP_PER_ACCOUNT`, `STIP_AI_DAILY_CAP_GLOBAL` | 6, 30 | Model calls per appraiser and in total per UTC day. Past a cap a request waits as queued (no call, no attempt used), the admin feed gets one alert and the appraiser one delay email; it drafts after midnight UTC |
| `STIP_AI_SERVER_FALLBACKS` | true | Server-side refusal fallback (`fallbacks: "default"`) |
| `STIP_STRIPE_SECRET_KEY` | | Restricted key: Checkout Sessions, Customers, Subscriptions (read), Billing Portal |
| `STIP_STRIPE_WEBHOOK_SECRET` | | `whsec_...` of the endpoint above |
| `STIP_STRIPE_PRICE_ID` | | `price_1URLprItIqiu5PpOewXljkED` ($29/month, product `prod_VSGMW9dA5qV4L2`). Not secret |
| `STIP_STRIPE_PAYMENT_LINK` | | `https://buy.stripe.com/fZuaEYaET6Cl3Xa3A00gw04`. Used, with `client_reference_id` and `prefilled_email`, only if the secret key isn't set |
| `STIP_STRIPE_PAYMENT_LINK_ID` | | `plink_1URLqGItIqiu5PpOmY2atyg7`, so its checkouts are recognised without an API lookup |
| `STIP_STRIPE_PORTAL_LOGIN_URL` | | Stripe's no-code portal login page. With the link and its id, this is "payment-link mode": production runs without `STIP_STRIPE_SECRET_KEY` |
| `STIP_STRIPE_PRODUCT_TAG` | stip | `metadata.product` on Stip's Stripe objects |
| `STIP_CUTOFF_HOUR_CT`, `STIP_SAME_DAY_DUE_HOUR_CT`, `STIP_NEXT_DAY_DUE_HOUR_CT` | 14, 17, 12 | The same-day rule in US Central |
| `STIP_HOLIDAYS` | | Comma list of `YYYY-MM-DD` treated as non-business days |
| `STIP_RETENTION_DAYS`, `STIP_RETENTION_SAFETY_MINUTES` | 7, 60 | Deletion is due 7 days minus 60 minutes after sending |
| `STIP_RUN_SCHEDULER`, `STIP_JOB_INTERVAL_SECONDS` | false, 900 | Run the jobs inside the web process instead of cron |
| `STIP_FORM_RATE_PER_HOUR`, `STIP_MAGIC_RATE_PER_HOUR` | 5, 5 | Per IP and per email |
| `STIP_SESSION_DAYS`, `STIP_MAGIC_LINK_MINUTES`, `STIP_EMAIL_LINK_DAYS` | 30, 20, 30 | Lifetimes |
| `STIP_CORS_ORIGINS` | | Standalone app only, if the form ever posts cross-origin |

## How the promises are kept

**Redaction (site, Privacy: "redacted for common identifiers before drafting, and you'll see what was removed").** `stip/redact.py` replaces subject addresses, loan, order, file and case numbers, and borrower names with `[subject]`, `[loan]`, `[borrower]` (numbered when there are several) in the request and notes before the model call, and stores the token-to-original mapping with the request. Comparable addresses stay, as the site says. Library replies and standing notes are re-redacted before they go into a prompt. The appraiser sees what was removed on the request page and in the receipt and draft emails; the admin sees it on the review page. Approved drafts are emailed with the originals restored. Limits: it finds identifiers by label and pattern ("Borrower:", "Loan #", "Subject:", street-address shapes); an unlabelled name in free text is not caught, which is why the site still asks appraisers to remove them and the reviewer reads the redacted text.

**The value boundary.** The prompt (`stip/ai/prompts/draft-v1.md`) forbids stating, changing, suggesting, defending or supporting a value. `stip/guard.py` then checks every sentence of every draft: a value term with change, suggestion or advocacy language, or with a figure, blocks the draft. The only value sentence allowed is a plain no-change line ("the opinion of value was not changed") backed by the appraiser's notes or followed by an `[APPRAISER: confirm ...]` flag. A blocked draft sits in the queue as "Blocked: value" with the findings; it can't be approved until it is edited and passes (checked again at approval). All five kit samples pass; 14 adversarial drafts are blocked (tests).

**Every draft is checked before it is sent.** Nothing is emailed until the agency's reviewer (the seller's `reviewer` role, through `/stip/agency/review`, `STIP_AGENCY_TOKEN`) or an admin approves it. The reading is done inside Stip: `/check` runs one review call on Stip's own key and returns only a verdict to the agency, which never sees the text; the reviewer escalates what it can't decide, and those stay in `/admin`. The queue shows the same-day cutoff (2 pm US Central), each item's age, its due time and whether it is overdue.

**Retention (site: "We delete your request and the draft from our own systems within 7 days of sending the draft, unless you ask us to keep the reply in your library").** At sending, `delete_after` = sent + 7 days - 60 minutes. The job clears the request, notes, redaction mapping, draft, edits, guard excerpts, feedback and the raw inbound email, and logs a `DeletionLog` row. The library keeps only reply text the appraiser chose to save, redacted, until they delete it. Requests that never get a draft are cleared 7 days after they close; feedback and cancel emails 7 days after arrival. The appraiser can also delete a request at once. The record (ref, dates, counts) stays so the dashboard can show history.

**No customer text in logs.** Logs and the admin activity feed carry ids, counts and codes only (tested by scanning the logs from a full run). AI calls are logged with prompt version, model, tokens and latency.

**Failures are never silent.** A failed model call marks the request failed, raises an admin alert and emails the appraiser that it is delayed (once). The cron job retries up to 3 times; the admin can retry by hand.

## Gaps Subomi should know about

- **Third-party retention.** Stip deletes its copy within 7 days. Outbound email goes through Resend, which keeps sent emails for 30 days on every plan (resend.com/pricing). Inbound goes through Postmark, which keeps message content for 45 days by default (7 days is a paid add-on). The privacy copy (site, dashboard, emails, pack) says exactly that: up to 30 days for emails we send, up to 45 days for emails sent to us. Anthropic's API keeps inputs and outputs for a limited period under its commercial terms (no training): confirm the current period, and consider asking for zero data retention. The site's promise reads as Stip's own deletion; it should not be stretched to cover these.
- **Attachments aren't read.** A PDF-only revision request gets an automatic "paste the text" reply and an admin alert.
- **Site copy.** The FAQ now answers "Is there an app or a login?" with the desk and the email sign-in, and Privacy lists redaction under the drafts that run today. What is still marked coming (the instant self-serve tool and report uploads) is genuinely not built. The old static `site/` is a visual reference only and was not changed.
- **The library vs the brief.** The task asked for a library of past requests and replies; the site promises the library keeps only reply text. The code follows the site: past requests appear as records (text deleted after 7 days), saved replies keep their text.
