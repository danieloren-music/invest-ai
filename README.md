# Portfolio Pulse AI

A personal market-intelligence dashboard with a Next.js frontend and FastAPI backend. It tracks holdings, shows Yahoo Finance history, scans public news feeds, generates cautious heuristic or Gemini-backed signals, and records forecast snapshots for later review.

> **Not financial advice.** Forecasts are experimental decision-support research, not a promise of performance or a recommendation to transact. Yahoo Finance and public RSS data can be delayed, incomplete, or unavailable.

## What is included

- `backend/app/main.py`: portfolio CRUD, quotes/history, news, recommendations, scan and accuracy endpoints.
- `backend/app/services/market_data.py`: Yahoo Finance quote/history fetching, caching, SMA/RSI/volume indicators and offline demo values.
- `backend/app/services/news_scanner.py`: Yahoo ticker news and public RSS ingestion, URL-hash deduplication and fault-isolated feed processing.
- `backend/app/services/ai_analyzer.py`: Gemini JSON structured outputs when configured, deterministic fallback otherwise.
- `backend/app/services/alerting.py`: deduplicated buy/sell/watch-out alerts and optional VAPID Web Push delivery.
- `backend/app/scheduler.py`: five-minute scheduled scan, including watchlist tickers, recommendations and technical/event alerts.
- `backend/app/db.py`: atomic JSON local persistence by default; optional Supabase storage.
- `backend/supabase/schema.sql`: PostgreSQL tables, indexes and per-owner RLS policies.
- `frontend/src/app/page.tsx`: responsive dashboard and live portfolio summary.
- `frontend/src/components/`: portfolio editing, charts, recommendation, news and forecast audit UI.
- `frontend/public/sw.js`: service-worker push receipt and notification click-through.

## Run locally

Requirements: Python 3.11+ and Node.js 20+.

The backend is intentionally restricted to loopback clients and the configured local frontend origin. It has no user login; do not expose it through a public interface or reverse proxy.

### Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API starts without secrets and seeds example holdings into `backend/data/portfolio-pulse.json`. If Yahoo Finance is unavailable, quote/chart fallbacks are marked **DEMO** in the UI and recommendation generation is skipped rather than treating simulated prices as live data. Open `http://127.0.0.1:8000/docs` to explore the API.

### Frontend

In another PowerShell terminal:

```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`. To change the backend URL, edit `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

## Vercel deployment status

For Hebrew, right-to-left setup instructions covering Supabase SQL, Gemini, Vercel, backend environment variables, and current deployment blockers, see [VERCEL-SETUP-HE.md](./VERCEL-SETUP-HE.md).

The root [`vercel.json`](./vercel.json) configures Vercel Services: `frontend/` serves the Next.js app, `backend/` serves FastAPI, `/api/*` and `/health` are routed to FastAPI on the shared origin. Connect the repository with its **root directory set to the repository root**, not `frontend/`.

The deployment still requires deliberate security configuration. This personal app has no application-level login. Enable Vercel **Deployment Protection** for every environment/domain that can reach the project before setting `VERCEL_DEPLOYMENT_PROTECTED=true`; otherwise the backend returns `503`. Do not expose the API without an access-control layer. Set `FRONTEND_ORIGIN` to the exact allowed origin(s), comma-separated when required, and configure Supabase for durable storage. The JSON file store is not persistent across serverless instances.

Vercel production/preview invocations skip APScheduler; persistent non-Vercel hosts still start it. The on-demand `POST /api/scan/run` runs inside a function, and `GET /api/cron/scan` requires `Authorization: Bearer <CRON_SECRET>`. Vercel Cron is configured once daily in `vercel.json` for plan compatibility; increase the schedule frequency only if the Vercel plan supports it. The Python function is limited to 300 seconds; market/RSS/Gemini calls use bounded timeouts and the serverless scan analyzes at most five pending news articles per invocation. Large portfolios can still take longer than the function limit, so use a persistent worker for frequent, complete scans.

For Vercel co-hosting, leave `NEXT_PUBLIC_API_URL` unset so the browser uses the same-origin `/api` rewrites. Set it to the external API's HTTPS origin only when using a separately hosted backend; allow the exact Vercel frontend origin in that backend's CORS and `FRONTEND_ORIGIN` configuration. Never put Supabase service-role, Gemini, `CRON_SECRET`, or VAPID private keys in `NEXT_PUBLIC_*` variables.

### Verify the running app

From PowerShell, with the backend running:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/scan/run
```

The manual scan contacts public RSS/Yahoo Finance endpoints and may take several seconds. Per-feed and per-ticker failures are logged and do not stop the rest of the scan.

The dashboard refreshes market and alert state every 30 seconds while visible. Use **Sync now** for an immediate scan. Theme choice is stored in browser local storage and otherwise follows the operating-system preference.

## Optional integrations

- **Gemini:** set `GEMINI_API_KEY` in `backend/.env`; `GEMINI_MODEL` defaults to `gemini-2.0-flash`. Without a key, analysis uses transparent deterministic heuristics.
- **Supabase:** apply `backend/supabase/schema.sql`, then set `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_USER_ID` in `backend/.env`. Use a service-role key only in the backend environment; never put it in the frontend. The service key bypasses RLS, so the configured owner UUID is applied to every query and write.
- **Scheduled scans:** APScheduler scans shortly after startup and then every `SCAN_INTERVAL_MINUTES` (minimum five minutes) on a persistent host. Vercel production/preview does not start APScheduler; it uses the protected `/api/cron/scan` HTTP trigger configured in `vercel.json`. The dashboard's **Sync now** button starts a scan immediately.
- **Alerts:** buy/sell signals, high-impact portfolio news, unusual volume, RSI extremes and near-term earnings create deduplicated alerts. Tune thresholds, mute tickers/rules, and snooze or mark alerts in Alert Center.
- **Browser notifications:** without VAPID keys, foreground browser notifications and in-app alerts work while the dashboard is open. For background push, generate a VAPID pair (for example `npx web-push generate-vapid-keys`), set `PUSH_VAPID_PUBLIC_KEY` and `PUSH_VAPID_PRIVATE_KEY` in `backend/.env`, restart the backend, open the dashboard on `localhost`, and choose **Alerts → Settings → Enable push**. The private key stays in the backend.
- **Push test:** with the dashboard subscription active, run this from `backend/` to generate and deliver a test alert:

  ```powershell
  @'
  from uuid import uuid4
  from app.services.alerting import create_alert

  create_alert(
      alert_type="WATCH_OUT",
      ticker="NVDA",
      affected_tickers=["NVDA"],
      title="Test push: NVDA watch-out",
      message="This is a manual end-to-end notification test.",
      why_it_matters="Confirms backend VAPID delivery and browser service-worker handling.",
      impact_score=3.0,
      confidence_score=99,
      severity="HIGH",
      source="Manual push test",
      dedupe_key=f"manual-test:{uuid4()}",
  )
  '@ | python -
  ```

## API

`GET /health`, `GET|POST /api/portfolio`, `PUT|DELETE /api/portfolio/{ticker}`, `GET /api/quote/{ticker}`, `GET /api/history/{ticker}?timeframe=1M`, `GET /api/news`, `GET /api/recommendations`, `POST /api/scan/run`, `GET /api/accuracy`, `GET /api/alerts`, `PATCH /api/alerts/{id}`, `GET|PUT /api/alerts/settings`, `GET|POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, `GET /api/push/config`, `POST|DELETE /api/push/subscribe`.

Supported history timeframes: `1D`, `5D`, `1M`, `6M`, `1Y`.

## Tuning

The deterministic signal weights and action thresholds live in `backend/app/services/ai_analyzer.py` (`recommend`). The Gemini prompt and strict news schema live in that file as well. Feed URLs and per-feed fault isolation are defined in `backend/app/services/news_scanner.py`. Scan interval and integration credentials are configured through environment variables.

## Tests

```powershell
cd backend
python -m pytest
```

Install the test dependencies first with `python -m pip install -r requirements-dev.txt`.
