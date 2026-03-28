# ⚖️ Contract Review Agent

> AI-powered legal contract analysis. Upload any contract, get a structured risk report in ~40 seconds.

![Risk Score](https://img.shields.io/badge/Risk%20Score-0--100-gold)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Claude](https://img.shields.io/badge/Claude-claude--sonnet--4--20250514-orange)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-teal)

## What it does

Contract Review Agent is an autonomous multi-agent system that analyses legal contracts and produces structured review reports in ~40 seconds — work that typically takes a lawyer 2–3 hours.

**Key capabilities:**
- Extracts and classifies 13+ clause types automatically
- Scores each clause HIGH / MEDIUM / LOW risk with reasoning
- Detects jurisdiction (UAE, EU, UK, US) and applies local compliance rules
- Flags missing standard protections (indemnity, liability cap, etc.)
- Generates redlined clause suggestions with improved wording
- Self-correcting: CritiqueAgent reviews and challenges initial analysis
- Produces downloadable JSON and Markdown reports

## Architecture

```
PDF Upload → PDFProcessor → Chunker → VectorStore (ChromaDB)
                                            ↓
                               LangGraph Pipeline:
                               ingest → classify → extract → risk
                                    → compliance → missing_clauses
                                    → redline → critique ──┐
                                                           ↓ (retry if low confidence)
                                              score → report_node
                                                          ↓
                                               ContractReport (JSON)
```

**Agent roles:**

| Agent | Responsibility |
|-------|---------------|
| ClassifyAgent | Identifies contract type, parties, jurisdiction |
| ExtractAgent | Pulls individual clauses from document chunks |
| RiskAgent | Scores each clause HIGH / MEDIUM / LOW with reasoning |
| ComplianceAgent | Applies jurisdiction-specific rules (UAE/EU/UK/US) |
| MissingClausesAgent | Detects absent standard protections |
| RedlineAgent | Rewrites risky clauses with suggested improvements |
| CritiqueAgent | Self-reflection loop — challenges and refines the analysis |
| ScoreAgent | Aggregates clause scores into an overall 0–100 risk score |
| ReportAgent | Assembles final structured ContractReport |

## Tech Stack

| Layer | Technology |
|-------|------------|
| Agent Orchestration | LangGraph |
| LLM | Claude claude-sonnet-4-20250514 (Anthropic) |
| PDF Processing | PyMuPDF |
| Vector Store | ChromaDB |
| API | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Observability | LangSmith |
| Containerisation | Docker |

## Results

Tested on real contracts:

| Contract | Type | Jurisdiction | Clauses | Risk Score | Time |
|----------|------|-------------|---------|------------|------|
| Mutual-NDA.pdf | NDA | EU | 13 | 72/100 | 48s |
| Employment Contract | Employment | UK | 13 | 78/100 | 40s |
| Covalen NDA | NDA | Generic | 9 | 78/100 | 36s |

## Quick Start

```bash
# Clone
git clone https://github.com/Saifalikhan21/contract-review-agent
cd contract-review-agent

# Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Add ANTHROPIC_API_KEY and LANGCHAIN_API_KEY to .env

# Run
uvicorn app.main:app --reload --port 8000  # Terminal 1
streamlit run frontend/streamlit_app.py    # Terminal 2

# Open
open http://localhost:8501
```

### Docker

```bash
docker-compose up --build
```

API: http://localhost:8000
Frontend: http://localhost:8501

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/review` | Upload PDF, start analysis |
| GET | `/api/v1/status/{job_id}` | Poll analysis progress |
| GET | `/api/v1/report/{report_id}` | Retrieve saved report |
| GET | `/api/v1/health` | Health check |

## Project Structure

```
contract-review-agent/
├── app/
│   ├── agent/
│   │   ├── graph.py          # LangGraph compiled pipeline
│   │   ├── nodes.py          # All 9 agent node functions
│   │   ├── prompts.py        # Claude prompt constants
│   │   └── state.py          # AgentState TypedDict
│   ├── api/
│   │   └── routes.py         # FastAPI route handlers
│   ├── core/
│   │   ├── config.py         # Settings (model, env vars)
│   │   ├── pdf_processor.py  # PyMuPDF extraction + chunking
│   │   └── vectorstore.py    # ChromaDB wrapper
│   ├── models/
│   │   ├── contract.py       # Pydantic v2 data models
│   │   └── responses.py      # API response schemas
│   ├── storage/
│   │   └── report_store.py   # JSON-on-disk report persistence
│   └── main.py               # FastAPI app entry point
├── frontend/
│   └── streamlit_app.py      # Premium dark UI
├── sample_contracts/         # Test PDFs
├── tests/
│   └── test_pipeline.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Report Structure

```json
{
  "report_id": "uuid",
  "filename": "contract.pdf",
  "contract_type": "EMPLOYMENT",
  "jurisdiction": "UAE",
  "parties": ["Employer Ltd", "John Doe"],
  "overall_risk_score": 72,
  "risk_summary": "High-risk contract — multiple unfavourable clauses...",
  "critical_flags": ["No liability cap", "Unilateral termination clause"],
  "clauses": [
    {
      "clause_type": "TERMINATION",
      "risk_level": "HIGH",
      "summary": "Employer may terminate without notice",
      "original_text": "...",
      "risk_reason": "...",
      "redlined_text": "...",
      "improvement_suggestion": "...",
      "confidence": 0.92
    }
  ],
  "missing_clauses": [
    {
      "clause_type": "LIABILITY_CAP",
      "importance": "HIGH",
      "description": "No limitation of liability clause found...",
      "suggested_text": "..."
    }
  ],
  "processing_time_seconds": 38.4,
  "created_at": "2026-03-22T17:02:00"
}
```

## Usage

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Review a contract
curl -X POST http://localhost:8000/api/v1/review \
  -F "file=@/path/to/contract.pdf" | jq .

# Retrieve a saved report
curl http://localhost:8000/api/v1/report/{report_id} | jq .

# Run tests
pytest tests/ -v
```

## Project Status

**Week 1 — Foundation** ✅
- [x] Full project scaffold
- [x] LangGraph multi-agent pipeline (9 nodes)
- [x] PDF processing & chunking
- [x] ChromaDB vector store with semantic retrieval
- [x] Pydantic v2 models
- [x] FastAPI endpoints
- [x] Docker setup

**Week 2 — Intelligence** ✅
- [x] LangSmith tracing integration
- [x] Async parallel Claude calls with semaphore rate limiting
- [x] Jurisdiction-aware compliance checking (UAE/EU/UK/US)
- [x] CritiqueAgent self-reflection loop
- [x] Redline generation with improvement suggestions

**Week 3 — Frontend** ✅
- [x] Premium dark UI (Streamlit)
- [x] Live pipeline progress animation
- [x] Full clause cards with redline diff viewer
- [x] Missing clauses tab with suggested language
- [x] JSON + Markdown export
- [x] Session history sidebar

**Week 4** — Planned
- [ ] Full integration test suite
- [ ] Architecture diagram
- [ ] Performance benchmarks
- [ ] Export to PDF/DOCX

## About

Built by **Saif Ali Khan** — AI Engineer with 3 years experience in NLP and LLM systems, MSc Data Analytics, NCI Ireland.

- 🔗 [GitHub](https://github.com/Saifalikhan21)
- 💼 Targeting AI Engineer roles in Dubai and Europe

*Project 3 of 3 in my AI Engineering portfolio.*

---
