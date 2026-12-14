# Digital Visibility Analyzer

Local SEO, AEO, and GEO audit platform for Windows.

- Frontend: `http://localhost:3000` (React + Vite)
- Backend: `http://localhost:8000` (Python FastAPI)
- Database: SQLite (`data/dva.db`)
- Reports: Excel files in `backend/reports/`

No cloud hosting is required. The application runs entirely on your machine.

## Prerequisites

- Windows 10/11
- Python 3.11+ ([python.org](https://www.python.org/downloads/)) — enable **Add python.exe to PATH** during install
- Node.js 18+ ([nodejs.org](https://nodejs.org/))

## Quick start

1. Open the `digital-visibility-analyzer` folder.
2. Double-click `start.bat`.
3. Wait for dependency installation on first run.
4. Browser opens to `http://localhost:3000`.

To stop both services, double-click `stop.bat`.

## Manual start (optional)

```bat
cd digital-visibility-analyzer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bat
cd digital-visibility-analyzer\frontend
npm install
npm run dev
```

## Features

- Single URL audits (SEO / AEO / GEO / complete)
- Bulk Excel upload (URLs in first column)
- Live job progress polling
- Detailed passed / failed / warning / not_tested checks
- Consolidated Excel report download
- Local audit history and dashboard stats

## Validation engines

Rule-based modules live under `backend/app/engines/`:

- `seo/` — title, meta, headings, alts, canonical, robots, viewport, OG, lang, links, content length, JSON-LD
- `aeo/` — FAQ/HowTo schema, Q&A patterns, answer blocks, lists/tables, speakable, author signals
- `geo/` — Organization/WebSite schema, llms.txt probe, dates, citations, entity clarity, factual blocks

Checks that need external AI APIs are marked `not_tested` with `requires_optional_ai_integration`. Core audits work without an AI key.

## Configuration

Copy `.env.example` to `.env` (done automatically by `start.bat` if missing).

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLite path |
| `REPORTS_DIR` | Excel output folder |
| `CORS_ORIGINS` | Allowed frontend origins |
| `AI_API_KEY` / `AI_ENABLED` | Optional future AI checks |

## API docs

Interactive OpenAPI docs: `http://localhost:8000/docs`

## Bulk Excel format

| url |
|---|
| https://example.com |
| https://example.com/about |

Header row is optional. Maximum 200 URLs per upload.

## Migrating later to an internal server

- Keep using env-based config (`DATABASE_URL`, host/port, CORS)
- Swap SQLite for Postgres by changing `DATABASE_URL` (SQLAlchemy models already isolate persistence)
- Serve the Vite production build (`npm run build`) behind your reverse proxy
- Point the frontend API base / proxy at the internal backend host

No rewrite is required for a standard internal deployment.

## Troubleshooting

**Python not found**  
Install Python 3.12+ and ensure it is on PATH, or install under `%LocalAppData%\Programs\Python\Python312` (detected by `start.bat`).

**Port already in use**  
Run `stop.bat`, or free ports 3000 and 8000:

```bat
netstat -ano | findstr ":3000"
netstat -ano | findstr ":8000"
taskkill /PID <pid> /F
```

**Frontend cannot reach API**  
Confirm backend window is running and `http://localhost:8000/api/health` returns JSON. Vite proxies `/api` to port 8000.

**Excel upload fails**  
Use `.xlsx` with URLs in column A. Include `http://` or `https://` (otherwise `https://` is assumed).

**Audit fails to fetch a page**  
Some sites block automated requests. Try another public URL. Timeout defaults to 20 seconds (`request_timeout` in config).

## Project structure

```
digital-visibility-analyzer/
  frontend/               React dashboard
  backend/app/            FastAPI application
    api/                  REST routers
    engines/seo|aeo|geo/  Independent validators
    services/             Crawl, orchestration, Excel
    database/             SQLite session + init
    models/               ORM + Pydantic schemas
  backend/reports/        Generated Excel reports
  data/                   SQLite database file
  start.bat / stop.bat
  requirements.txt
  README.md
```
