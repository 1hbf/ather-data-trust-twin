# Ather Data Trust Twin MVP

Starter implementation for Ather, a data governance platform that scans datasets, classifies sensitive fields, evaluates quality, estimates privacy risk, and produces an AI/open-data readiness decision.

## Included

- FastAPI backend
- Dataset upload endpoint for CSV/XLSX
- Rules + lightweight AI-style governance engine
- Field classification for direct identifiers, quasi-identifiers, and sensitive categories
- Quality scoring, privacy risk scoring, AI readiness, and open data readiness
- Basic lineage evidence graph
- Plain-English governance report
- Next.js frontend dashboard

## Run backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

## Test file

Use `backend/tests/sample_beneficiary_data.csv`.

## Next production upgrades

Authentication, database persistence, user roles, audit logs, real data connectors, policy-as-code versioning, stronger ML/LLM layer, and full lineage graph visualization.
