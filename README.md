# PeopleFlow — Complete Full-Stack Project
### Unified Employee Operations & Workflow Automation Platform
**One request → correct department → automated workflow → complete resolution.**

Frontend, backend, database, AI routing, policy RAG, approval workflows,
notifications, analytics, integrations and audit logs — all working together.

## Run it (one command, no installs)
```bash
cd peopleflow
python3 run.py
```
Open **http://localhost:8000** and sign in (password `demo123` for all):
`giridhar@` employee · `kavita@` HR admin · `priya@` HR manager ·
`rahul@` manager · `amit@` IT · `rohan@` admin staff · `neha@` finance ·
`admin@` super admin — all `@peopleflow.demo`.
Reset demo data anytime: `python3 run.py --reset`.

Only Python 3 is needed. No pip install, no npm, no database setup —
the backend uses the standard library + SQLite so it runs anywhere.
`PeopleFlow-FINAL.html` is the offline backup demo (double-click, no server).

## What actually works (tested end-to-end, 22/22 checks)
Run the proof yourself: `python3 backend/tests/test_fullstack_api.py`
- **Auth & RBAC** — PBKDF2 password hashing, HS256 JWT, 8 roles, server-side
  permission checks (e.g. IT role gets 403 on payroll; employees see only
  their own tickets).
- **AI smart requests** — natural language → classification (department,
  category, priority, approval, confidence) → business-rule validation →
  ticket + approval + notifications + audit entry in the database.
  Duplicate detection, human review for sensitive/low-confidence requests,
  SLA due dates, escalation, routing correction, feedback.
- **Policy RAG** — TF-IDF vector retrieval over approved policies, grounded
  answers with source document, refuses unknown questions.
- **Workflow automation** — manager approvals, onboarding (9 auto-tasks),
  leave with balance validation, DSAR with identity/human-review tracking.
- **Payroll & documents** — restricted dummy payslip, document requests.
- **Notifications & analytics** — in-app notifications; analytics computed
  from live database records.
- **Integrations** — adapter layer for Keka, Google Sheets, email, webhook,
  LMS. Webhook/email/LLM become live the moment env vars are set (below);
  until then they are honestly labelled mock and every dispatch is audit-logged.
- **Audit log** — every sign-in, ticket, approval, rule and integration event.

## Enable live AI + integrations (optional)
Copy `.env.example` values into your environment, e.g.:
```bash
LLM_API_KEY=... LLM_BASE_URL=https://api.openai.com/v1 LLM_MODEL=gpt-4o-mini python3 run.py
WEBHOOK_URL=https://hooks.slack.com/... python3 run.py
```
With an LLM key, classification and policy answers use the LLM (structured
JSON, validated by backend rules, automatic fallback if it fails).
Without one, the deterministic classifier + local RAG run — app still works.

## Architecture
```
frontend/   index.html + styles.css + app.js  (API-driven UI, 11 views)
backend/app/
  server.py     REST API, RBAC, workflow engine, integration dispatch
  db.py         SQLite schema + synthetic seed data
  security.py   PBKDF2 hashing + JWT
  ai.py         LLM abstraction + fallback + TF-IDF policy RAG
  classifier.py deterministic request classifier (unit-tested)
  main.py       FastAPI entry point for the production migration path
database/schema.sql   PostgreSQL + pgvector production schema
docs/         requirements, architecture, demo script, phases
run.py        one-command launcher
```
Production path: swap SQLite for PostgreSQL/pgvector, serve the API via
FastAPI/uvicorn, move the UI to Next.js, connect Keka/Sheets with authorized
credentials. The API contracts and workflows stay the same.
