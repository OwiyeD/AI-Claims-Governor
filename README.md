# ClaimGov AI

An Enterprise AI Governance Agent for Insurance Claims Decisioning — hackathon prototype (Byte Force).

Sits on top of an insurer's existing e-KYC, AML, deduplication, and fraud-scoring systems, fuses their outputs into
one **evidence graph**, and turns that into a single governed, explainable, auditable decision — a **Governance
Score**, a policy-compliance check, a bias check, an immutable audit trail, and (where warranted) a mandatory
human-review gate. It does not replace an insurer's AI. It governs it.

Full spec: `ClaimGov_AI_Hackathon_Documentation_v2.docx`. This prototype implements Sections 5, 7, 8, 9, 10, 11, 15,
16, and 17 end to end, fully locally — no AWS credentials or external network calls required. All "AI Services"
(e-KYC, AML, fraud scoring, OCR, LLM explanations) are simulated per the doc's stated 3-day-build approach
("simulates the insurer's ecosystem with mocked JSON payloads, not live integrations").

## Stack

- **Backend**: Python + FastAPI orchestration engine, six agents (Intake, Evidence, Policy, Risk, Governance, Human
  Review), SQLite for the evidence graph and the hash-chained immutable audit log.
- **Frontend**: React + TypeScript + Vite, Tailwind CSS, React Router, Recharts (the doc Section 18.1 primary
  dashboard choice — this branch replaces the `main` branch's Streamlit rapid-prototype frontend with it).

## Setup

Backend:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Frontend:

```bash
cd frontend
npm install
```

## Run

Two processes, in separate terminals (from the project root):

```bash
# Terminal 1 -- backend
uvicorn backend.main:app --reload

# Terminal 2 -- frontend
cd frontend
npm run dev
```

Vite serves the app at `http://localhost:5173`; FastAPI docs are at `http://localhost:8000/docs`. The frontend reads
the backend URL from `VITE_API_BASE` (see `frontend/.env.example`), defaulting to `http://127.0.0.1:8000`. Backend
CORS is already open (`allow_origins=["*"]`) so no proxy config is needed.

To build/preview a production bundle: `npm run build && npm run preview` (from `frontend/`).

## Run the tests

```bash
pytest
```

`tests/test_pipeline.py` reproduces the doc's worked example (Claim `OM-2025-001942`, Section 9/16) exactly:
Governance Score **96**, component breakdown 89/100/100/94/100/100, human review **REQUIRED**, action
**INVESTIGATE** — plus three more mock claims covering an auto-approve path, a hard policy denial, and a bias-monitor
failure.

## Demo script (doc Section 20/21)

1. **Submit Claim** (`/submit`) — pick `OM-2025-001942` (police abstract + vehicle photos + medical report + repair
   estimate, per the doc's walkthrough) and run the pipeline. Point out this is the doc's own worked example.
2. **Decision Card** (`/claims/:claimId`) — instead of a bare fraud score, show the composite view: Decision
   Confidence 94%, Evidence Quality 89%, Policy Compliance PASS, Explainability 100%, Bias Check PASS, **Human
   Review Required**, Governance Score 96. Open the Governance Scorecard breakdown and the evidence graph table
   underneath.
3. **Human Review** (`/claims/:claimId/review`) — try to `APPROVE` as a `claims_officer` without manager approval →
   the segregation-of-duties gate rejects it (Section 11.1, closing the "42% internal fraud" / "inadequate
   segregation of duties" gap). Then submit with a justification and `manager_approved` checked → it goes through.
4. **Audit Trail** (`/audit`) — show the override entry hash-chained onto the pipeline's own entries; the
   chain-integrity banner verifies live on every load.
5. **Governance Dashboard** (`/dashboard`) — process a couple more mock claims (`OM-2025-002011` clean,
   `OM-2025-002233` lapsed policy, `OM-2025-002390` bias anomaly) so the dashboard shows a mixed portfolio: average
   Governance Score, action mix, and the 2024→2025 fraud-averted decline from the doc's industry evidence (Section
   3), framed as the gap this tool is built to close.

## Project layout

```
backend/
  main.py                 FastAPI routes
  models.py                Claim intake schema (doc Section 16.1 contract)
  db.py                    SQLite schema + helpers
  pipeline.py               Orchestrates the six-agent run per claim
  mocks/                   Simulated e-KYC/AML/dedup/fraud/vendor connectors + 5 canned claims
  agents/                  Intake, Evidence, Policy, Risk, Governance, Human Review agents
  governance/               Governance Score formula (doc Section 9) + simulated explanation
  audit/                   SHA-256 hash-chained audit trail
frontend/
  src/api/                 client.ts (fetch wrapper) + types.ts (TS mirror of the backend's JSON contracts)
  src/context/             LastClaimContext -- remembers the last processed claim across pages
  src/components/          NavBar, StatusPill, ScoreBar
  src/pages/               Home, SubmitClaim, DecisionCard, HumanReview, AuditTrail, GovernanceDashboard
tests/
  test_pipeline.py          Regression test against the doc's worked example
```

## What's simulated vs. real

Per doc Section 17: OCR, claim summarization, medical-report understanding, and fraud explanation are the
AI-flagged components — here they're deterministic template functions standing in for Bedrock/Textract calls
(clearly isolated in `backend/mocks/connectors.py` and `backend/governance/explain.py` so swapping in real Bedrock
calls later only touches those two files). Policy lookup, governance rules, approval workflow, audit logs, and role
permissions are deliberately deterministic Python, exactly as the doc specifies.
