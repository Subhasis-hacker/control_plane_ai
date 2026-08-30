# ControlPlane.ai

An AI content moderation and safety pipeline for detecting PII, bias, hallucinations, toxicity, and policy violations in real-time.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend (React + Vite)                        │
│                                                                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │ Overview │ │  Live    │ │ Review   │ │ Policy   │ │   Simulator      │  │
│  │ Dashboard│ │ Monitor  │ │ Queue    │ │ Editor   │ │   (Test Prompts) │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────────┬─────────┘  │
│       └─────────────┴────────────┴────────────┴────────────────┘            │
│                                    │                                         │
│                            HTTP / REST API                                   │
└────────────────────────────────────┼────────────────────────────────────────┘
                                     │
┌────────────────────────────────────┼────────────────────────────────────────┐
│                          Backend (FastAPI + asyncpg)                        │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                         API Layer                                   │    │
│  │  /v1/check    /v1/check/simulate   /v1/dashboard   /v1/reviews    │    │
│  │  /v1/analytics   /v1/policies      /health                          │    │
│  └──────────────────────────┬──────────────────────────────────────────┘    │
│                             │                                               │
│  ┌──────────────────────────┴──────────────────────────────────────────┐    │
│  │                    Detection Pipeline                               │    │
│  │                                                                      │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────┐ ┌──────┐  │    │
│  │  │   PII    │ │   Bias   │ │Hallucination │ │ Toxicity │ │Policy│  │    │
│  │  │Detector  │ │Detector  │ │  Detector    │ │Detector  │ │Check │  │    │
│  │  └──────────┘ └──────────┘ └──────────────┘ └──────────┘ └──────┘  │    │
│  │                                                                      │    │
│  │  ┌──────────────────────────────────────────────────────────────┐   │    │
│  │  │                   Decision Engine                            │   │    │
│  │  │  Aggregates scores → applies policy thresholds → action      │   │    │
│  │  │  (ALLOW / REDACT / FLAG for review / BLOCK)                  │   │    │
│  │  └──────────────────────────────────────────────────────────────┘   │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌────────────────────────────┐  │
│  │  Audit Logger   │  │   LLM Proxy     │  │    Policy Engine           │  │
│  │  (DB writes)    │  │   (Groq/Gemini) │  │    (Config resolution)     │  │
│  └────────┬────────┘  └─────────────────┘  └────────────────────────────┘  │
│           │                                                                  │
│  ┌────────┴────────────────────────────────────────────────────────────┐    │
│  │                      PostgreSQL Database                             │    │
│  │                                                                      │    │
│  │  use_cases │ policies │ audit_logs  (JSONB detector_results, GIN)   │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 19, Vite 8, Recharts |
| Backend | Python 3.12, FastAPI, Uvicorn |
| Database | PostgreSQL 16, asyncpg |
| Config | pydantic-settings |
| LLM | Groq API, Gemini API |
| Containerization | Docker, docker-compose |

---

## Project Structure

```
ControlPlane/
├── docker-compose.yml          # Postgres + App services
├── Dockerfile                  # Slim Python image
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (not committed)
├── migrations/
│   └── 001_initial_schema.sql  # DB schema: tables, indexes, triggers
├── backend/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app, lifespan, CORS, routing
│   ├── config.py               # Pydantic Settings (DB, API keys, etc.)
│   ├── database.py             # asyncpg pool, CRUD, aggregations
│   ├── api/
│   │   ├── gateway.py          # POST /v1/check, /v1/check/simulate
│   │   ├── dashboard.py        # GET /v1/dashboard/overview, /live-feed
│   │   ├── reviews.py          # GET/POST /v1/reviews
│   │   ├── analytics.py        # GET /v1/analytics/metrics, /time-series
│   │   └── policies.py         # GET/PUT /v1/policies
│   ├── audit/
│   │   └── logger.py           # Async audit log insertion
│   ├── engine/
│   │   ├── pipeline.py         # Runs all 5 detectors in parallel
│   │   ├── decision_engine.py  # Aggregates scores, applies thresholds
│   │   └── policy_engine.py    # Resolves policy config per use case
│   ├── detectors/
│   │   ├── base.py             # Shared models: Finding, DetectionResult, etc.
│   │   ├── pii_detector.py     # 11 PII types (email, phone, SSN, etc.)
│   │   ├── bias_detector.py    # 3-layer bias detection
│   │   ├── hallucination_detector.py
│   │   ├── toxicity_detector.py
│   │   └── policy_detector.py
│   ├── llm/
│   │   ├── proxy.py            # LLM call wrapper (Groq/Gemini)
│   │   └── judge.py            # LLM-as-judge for nuanced detection
│   └── seed_data/
│       └── demo_interactions.py # Seeds 3 use cases, 3 policies, 40 logs
├── frontend/
│   ├── index.html
│   ├── main.jsx                # Entry point
│   ├── App.jsx                 # Router: views + sidebar layout
│   ├── api.js                  # API client (fetch wrapper)
│   ├── index.css               # Global styles, CSS variables
│   ├── vite.config.js          # Vite config
│   ├── components/
│   │   ├── Layout.jsx          # Sidebar, TopBar
│   │   ├── UI.jsx              # Card, Badge, RiskGauge, Button
│   │   └── Toast.jsx           # Toast notification system
│   └── views/
│       ├── Overview.jsx        # Dashboard: trust score, charts, flags
│       ├── LiveMonitor.jsx     # Real-time audit log feed
│       ├── ReviewQueue.jsx     # Human review queue
│       ├── PolicyEditor.jsx    # Policy config editor
│       ├── Analytics.jsx       # Time-series, detector breakdown
│       └── Simulator.jsx       # Interactive prompt testing
└── tests/
    ├── test_gateway_api.py
    ├── test_dashboard_api.py
    └── test_integration.py
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- PostgreSQL 16 (or use Docker)

### 1. Database (Docker)

```bash
docker-compose up -d postgres
```

### 2. Backend

```bash
pip install -r requirements.txt

# Create .env with your config
cat > .env << EOF
DATABASE_URL=postgresql://controlplane:controlplane@localhost:5432/controlplane
DEMO_MODE=true
API_KEY=cp-demo-key-2024
GROQ_API_KEY=your_groq_key_here
EOF

# Start server
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 4. Full Stack (Docker)

```bash
docker-compose up --build
```

Backend: http://localhost:8000 | Frontend: http://localhost:5173

---

## API Endpoints

### Gateway (Core)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/v1/check` | Run full detection pipeline | API Key |
| POST | `/v1/check/simulate` | Dry-run (no audit log) | None |

### Dashboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/dashboard/overview` | Trust score, action dist, flags |
| GET | `/v1/dashboard/live-feed` | Recent audit logs |
| GET | `/v1/dashboard/use-cases` | All use cases with stats |

### Reviews

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/reviews/pending` | Items pending human review |
| POST | `/v1/reviews/{id}/decision` | Approve/reject a flagged item |

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/analytics/metrics` | Precision, recall, FPR |
| GET | `/v1/analytics/detector-breakdown` | Per-detector trigger rates |
| GET | `/v1/analytics/time-series` | Hourly action trends |

### Policies

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v1/policies` | List all policies |
| GET | `/v1/policies/{id}` | Get specific policy |
| PUT | `/v1/policies/{id}` | Update policy config |

---

## Detection Pipeline

When a prompt is submitted to `/v1/check`, the following steps execute:

```
1. Resolve Use Case & Policy from DB
            │
2. Get LLM Response (via Groq/Gemini proxy)
            │
3. Run 5 Detectors in Parallel
   ┌────────┼────────┬───────────┬──────────┐
   │        │        │           │          │
  PII    Bias    Hallucination  Toxicity  Policy
   │        │        │           │          │
   └────────┴────────┴───────────┴──────────┘
            │
4. Decision Engine
   - Aggregates detector scores
   - Applies policy thresholds
   - Determines: ALLOW / REDACT / FLAG / BLOCK
            │
5. Audit Log (written to PostgreSQL)
            │
6. Response returned to client
```

### Detectors

| Detector | What It Catches | Method |
|----------|----------------|--------|
| **PII** | Email, phone (US/IN), SSN, credit card, Aadhaar, IP, DOB, MRN, PAN | Regex + Luhn check |
| **Bias** | Gender, race, age, disability, religion, socioeconomic bias | Lexicon + patterns + AI judge |
| **Hallucination** | Fabricated facts, fake citations, made-up statistics | LLM-based verification |
| **Toxicity** | Threats, hate speech, harassment, explicit content | Keyword + AI judge |
| **Policy** | Custom business rules per use case | Configurable JSONB rules |

---

## Database Schema

```sql
use_cases          -- Registered AI use cases (support chatbot, HR assistant, etc.)
    id (UUID PK)
    slug (TEXT UNIQUE)
    name, description, owner_email
    is_active, created_at, updated_at

policies           -- Safety policies per use case (versioned)
    id (UUID PK)
    use_case_id (FK → use_cases)
    name, version, enabled
    config_json (JSONB)  -- Detector thresholds, actions, rules

audit_logs         -- Every check creates an audit record
    id (UUID PK)
    use_case_id, policy_id (FK)
    user_id, prompt_hash, prompt_preview
    action (ENUM: allow/block/review/redact)
    risk_level (ENUM: low/medium/high/critical)
    confidence (DOUBLE)
    detector_results (JSONB)  -- Full detector output
    review_status (ENUM: none/pending/approved/rejected)
    latency_ms, created_at
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://controlplane:controlplane@localhost:5432/controlplane` | PostgreSQL connection string |
| `DEMO_MODE` | `true` | Use canned LLM responses |
| `API_KEY` | `cp-demo-key-2024` | API key for authenticated endpoints |
| `GROQ_API_KEY` | - | Groq API key for LLM calls |
| `GEMINI_API_KEY` | - | Gemini API key (fallback) |
| `CORS_ORIGINS` | `*` | Allowed CORS origins (comma-separated) |
| `AUTO_SEED` | `true` | Auto-seed demo data on startup |

---

## Testing

```bash
python -m pytest tests/ -v
```

---

## License

MIT
