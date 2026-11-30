# EXAMORA
**Prepare. Practise. Perform.**

EXAMORA is a mobile-first examination-preparation platform. This repository starts with the engineering foundation and the first design documents for the question-bank and CBT core.

## Current milestone: Phase 0 — Engineering foundation

Included:
- React + TypeScript + Vite + Tailwind frontend starter
- Django + Django REST Framework backend starter
- PostgreSQL-ready configuration
- Health-check API
- Architecture, initial data model, CBT lifecycle, API contract, access-control, security, and content-governance documents
- Environment templates and local Docker Compose for PostgreSQL + Redis

Not included yet:
- Production authentication
- Question authoring or import workflows
- Practice/CBT implementation and scoring
- Paystack integration
- AI provider integration
- Official JAMB questions or syllabus content

Those features are intentionally not represented as complete.

## Requirements
- Node.js 20.12+ and npm
- Python 3.12+
- Docker Desktop (recommended for local PostgreSQL and Redis)

## Quick start

### 1. Configure environment
```bash
cp .env.example .env
```
Review `.env`. The example values are local-development placeholders only.

### 2. Start infrastructure
```bash
docker compose up -d db redis
```

### 3. Start backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
# First time only: generate and commit the migrations (they are not in the repo yet)
python manage.py makemigrations accounts examinations question_bank subscriptions assessments
python manage.py migrate
python manage.py seed_demo      # DEMO data + two staff logins (see command output)
python manage.py runserver
```
Health check: http://127.0.0.1:8000/api/v1/health/

### 4. Start frontend
In another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the URL printed by Vite (normally http://localhost:5173).

## Useful checks
```bash
# frontend
cd frontend
npm run lint
npm run typecheck
npm run build

# backend (with the virtual environment active)
cd backend
python manage.py check
DJANGO_SETTINGS_MODULE=config.settings.test python manage.py test
```

## Configuration
See `.env.example`. Never commit a real `.env`, API key, database password, payment secret, or signing key.

## Project structure
```text
examora/
├── docs/
├── frontend/
├── backend/
├── infrastructure/
├── scripts/
├── .env.example
├── .gitignore
└── docker-compose.yml
```

## Engineering status
- [x] Initial monorepo scaffold
- [x] Architecture and core domain design draft
- [x] Initial CBT lifecycle and invariants
- [x] Versioned health-check endpoint
- [ ] Confirm unresolved product rules before implementing them
- [x] Authentication (session + CSRF), custom user — code written, **not yet run**
- [x] Question bank + editorial workflow + access rules + practice slice — code written, **not yet run**
- [ ] Timed CBT lifecycle
- [ ] Automated integration and end-to-end tests

See `docs/` for design details and `docs/PROJECT_STATUS.md` for the next implementation sequence.
