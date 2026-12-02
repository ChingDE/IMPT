# IMPT — Intelligent Mutation Prioritization Tool

**NovaSoft · FEU Institute of Technology · A.Y. 2025–2026**

Cost-effective mutation testing for Java and JavaScript projects. IMPT scores, reduces and selects mutants so a test run fits a time budget, then estimates the full mutation score from the mutants it ran.

- Web app: https://www.impt.it.com
- API: https://api.impt.it.com (interactive docs at `/docs`)

---

## What it does

- **Test sessions:** upload a project as a zip, import a repository from a linked GitHub account, or pick one of the 22 bundled FOSS projects. Choose the mutation operators and a time budget, then start the run.
- **Mutation testing:** PIT for Java (Maven) and Stryker for JavaScript, each run inside a Docker sandbox container.
- **Selection strategies:** IMPT (the default), random, and operator-based, with an optional exhaustive baseline run for comparison.
- **Results:** the mutation score with a confidence interval, time saved, a per-mutant table, a comparison with the exhaustive baseline, reports across sessions, and CSV, HTML and JSON exports.
- **Accounts:** sign-up with email verification, password reset, GitHub account linking, and email notifications (session complete and security alerts, each switchable in Profile & Settings). Changing or resetting a password signs the account out on every device.
- **Admin dashboard:** system statistics and charts, user management, system configuration, and audit logs with CSV export.

### The five IMPT algorithms

| Algorithm | File | Purpose |
|---|---|---|
| 1. Multi-factor scoring | `impt/algorithms/scoring.py` | Ranks mutants by how useful they are likely to be |
| 2. Subsumption reduction | `impt/algorithms/subsumption.py` | Removes mutants that others already cover |
| 3. Knapsack time budget | `impt/algorithms/optimization.py` | Picks the set of mutants that fits the time budget |
| 4. Wilson CI extrapolation | `impt/algorithms/extrapolation.py` | Estimates the full mutation score and its confidence interval |
| 5. Execution time estimation | `impt/algorithms/time_estimation.py` | Predicts how long each mutant takes to run |

`impt/engine.py` (`IMPTEngine`) runs them in order.

---

## Architecture

| Part | Technology | Where it runs |
|---|---|---|
| Frontend | React 19 and Vite 8 | Vercel (`www.impt.it.com`) |
| API | FastAPI on Python 3.12 | Docker container on a Google Cloud Compute Engine VM (Singapore) |
| Job queue | Celery worker and beat, with Redis 7 as the broker | Docker containers on the same VM |
| Test sandbox | `impt-sandbox` image: JDK 17, Maven, Node.js 20, Stryker | Started by the worker through the Docker socket |
| Database | PostgreSQL 16 | Neon (Singapore) |
| HTTPS | Caddy reverse proxy with Let's Encrypt | On the VM |
| DNS | Cloudflare (`api` record set to DNS only) | — |
| Email | Gmail API (OAuth2) | — |

---

## Requirements

**Local development**

| Tool | Version |
|---|---|
| Python | 3.12 |
| Node.js | 20.19+ or 22.12+ (required by Vite 8) |
| Docker | Only needed to run mutation tests locally |

**Production server (as deployed)**

| Item | Value |
|---|---|
| Machine | Google Cloud `e2-standard-2` (2 vCPUs, 8 GB), region `asia-southeast1` |
| OS | Ubuntu 24.04 LTS |
| Disk | 50 GB balanced persistent disk |
| Software | Docker Engine with the Compose plugin, Caddy, Git |

The sandbox defaults (`SANDBOX_MEMORY=2g`, `SANDBOX_CPUS=2`) need at least 2 vCPUs; Docker refuses `--cpus` higher than the machine's vCPU count.

---

## Local development

### 1. Clone the repository

```bash
git clone git@github.com:ChingDE/IMPT.git
cd IMPT
```

The `foss/` projects are stored as links to commits, so the clone creates their folders empty. To run tests on them, unpack the FOSS snapshot (`foss_sources.tar.gz`) into the repository's top folder. `scripts/clone_foss_projects.sh` clones them from their sources instead, into `~/impt/foss` (the server layout).

### 2. Set up Python

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the tests

```bash
PYTHONPATH=. python -m pytest tests/ -v
# Expected: 108 passed
```

### 4. Start the API

```bash
PYTHONPATH=. python scripts/run_local.py
# API:  http://127.0.0.1:8000
# Docs: http://127.0.0.1:8000/docs
```

No `.env` file is needed locally: `scripts/run_local.py` uses a SQLite database (`impt_local.db`), and without Redis, jobs run in a background thread instead of Celery. Emails are not sent unless the `GMAIL_*` variables are set.

### 5. Start the frontend

```bash
cd frontend
npm install
npm run dev
# http://localhost:3000 (requests to /api go to the local API)
```

### 6. Run the algorithm demo (no Docker needed)

```bash
PYTHONPATH=. python cli/run_demo.py --mutants 40 --budget 300 --kill-rate 0.72
```

---

## Production

The step-by-step setup is in the **IMPT Redeployment Guide (Hostinger → Google Cloud + Neon)**. The server runs its own low-memory `docker-compose.yml` from that guide (one API process, one test job at a time, a local Redis container); the one in this repository is the original DigitalOcean version.

### Updating the server

Push to `main`, then on the server as `imptuser`:

```bash
cd ~/impt
git pull
docker compose up -d --build
curl http://localhost:8000/api/health
# {"status":"ok","version":"2.0.0","db":"ok","worker":"ok (celery)"}
```

If `sandbox/` changed, also rebuild the sandbox image with `docker build -t impt-sandbox:latest sandbox/`. Vercel deploys the frontend on its own when `main` changes.

The containers restart on their own after a reboot (`restart: unless-stopped`), so the systemd unit in `deploy/` isn't used on Google Cloud.

### Database changes

The production database's `alembic_version` table is empty, so **don't run `alembic upgrade head`** on it. Columns added since the restore (currently the notification preferences, migration `006`) are added by the API itself when it starts (`db/database.py`). The files in `scripts/migrations/` record each change.

---

## Project structure

```
IMPT/
├── impt/                  # Core algorithm engine
│   ├── algorithms/        # The five IMPT algorithms
│   ├── models/            # Domain models (Mutant, Project, Result)
│   └── engine.py          # IMPTEngine orchestrator
├── adapters/              # PIT (Java) and Stryker (JavaScript) adapters, factor enricher
├── api/                   # FastAPI application
│   ├── routers/           # auth, users, sessions, jobs, foss, github, analytics, admin, health, ws
│   ├── schemas/           # Pydantic request and response models
│   ├── auth.py            # Password hashing and sign-in tokens
│   ├── middleware.py      # Rate limiting and request size limits
│   └── security_alerts.py # Security alert emails
├── config/                # Settings read from environment variables
├── db/                    # SQLAlchemy models, repositories, admin seed
├── worker/                # Celery app and tasks (runs the mutation jobs)
├── services/              # Gmail API email; encryption of stored GitHub tokens
├── sandbox/               # Dockerfile for the impt-sandbox test image
├── foss/                  # 22 benchmark FOSS projects (links to commits)
├── frontend/              # React app (Vite); deployed to Vercel
├── tests/                 # Unit, integration, adapter and API tests
├── scripts/               # Local server, migrations, FOSS setup, analysis scripts
├── deploy/                # Caddyfile, plus legacy DigitalOcean files (nginx, systemd, setup script)
├── cli/                   # Algorithm demo
├── Dockerfile             # API and worker image
└── docker-compose.yml     # Original DigitalOcean compose file
```

---

## Environment variables

Production values live in `.env` on the server, which is never committed. `.env.hostinger.example` lists every variable the current setup uses; `.env.example` is the older DigitalOcean template.

| Variable | Description |
|---|---|
| `DATABASE_URL`, `DATABASE_URL_SYNC` | Neon PostgreSQL, direct host (not `-pooler`); `?ssl=require` for asyncpg, `?sslmode=require` for psycopg2 |
| `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | The Redis container (`redis://redis:6379/0`) |
| `SECRET_KEY` | Signs sign-in tokens (64-character hex) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | How long a sign-in lasts |
| `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`, `EMAIL_FROM` | Gmail API email |
| `FRONTEND_URL`, `API_BASE_URL`, `ALLOWED_ORIGINS` | Links in emails, GitHub callback, CORS |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | GitHub account linking |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_MINUTES` | Account lockout after failed sign-ins |
| `RATE_LIMIT_REQUESTS_PER_MINUTE`, `RATE_LIMIT_AUTH_PER_MINUTE` | Request limits (general, and for sign-in endpoints) |
| `FILE_RETENTION_DAYS`, `DATA_RETENTION_YEARS` | Uploaded files are deleted this many days after they were last uploaded or tested (default `90`); accounts and security logs this many years after collection (default `5`). Both run daily from Celery beat |
| `SANDBOX_MEMORY`, `SANDBOX_CPUS` | Memory and CPU limit for each test run (defaults `2g` and `2`) |
| `DOCKER_GID` | The server's `docker` group ID, so the containers can start sandbox runs |

---

## Running tests

```bash
# All tests
PYTHONPATH=. python -m pytest tests/ -v

# By type
PYTHONPATH=. python -m pytest tests/unit/ -v
PYTHONPATH=. python -m pytest tests/integration/ -v
PYTHONPATH=. python -m pytest tests/adapters/ -v
PYTHONPATH=. python -m pytest tests/api/ -v
```

---

## Team

- Daniel Emile F. Ching
- Jacy Ahrone N. Laurente
- James Lawrence C. Vicente

**Adviser:** Dr. Angelo C. Arguson  
**Course:** CS0033 — Software Engineering  
**Term:** 3rd Term, A.Y. 2025–2026
