# Deploy PeopleFlow (free, 10 minutes)

PeopleFlow needs no installs: Python standard library + SQLite.
The server reads the PORT environment variable and binds 0.0.0.0,
so it deploys on Render / Railway / Fly.io as-is.

## Option A — Render (recommended, free)
1. Push this folder to a GitHub repository.
2. Go to render.com -> sign up with GitHub.
3. New + -> Blueprint -> select the repository (render.yaml is included)
   OR New + -> Web Service -> select repo and set:
   - Runtime: Python
   - Build command: echo ok
   - Start command: python3 run.py
   - Plan: Free
4. Click Deploy. Wait 2-3 minutes.
5. Open the URL Render gives you, e.g. https://peopleflow.onrender.com
6. Login: giridhar@peopleflow.demo / demo123

Note: free services sleep after inactivity; first open may take ~30-60s.
SQLite data resets on redeploy/restart on free plans (demo data reseeds).

## Option B — Railway
1. railway.app -> New Project -> Deploy from GitHub repo.
2. Start command: python3 run.py (Procfile included).
3. Settings -> Networking -> Generate Domain.

## Environment variables (optional, for live integrations)
- LLM_API_KEY / LLM_BASE_URL / LLM_MODEL — live AI classification
- WEBHOOK_URL — integration webhook
- SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASS — email notifications

## Production next phase
PostgreSQL (schema in database/schema.sql), persistent disk or managed DB,
custom domain, HTTPS (automatic on Render/Railway), real Keka credentials.
