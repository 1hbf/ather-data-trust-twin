# Ather Backend MVP

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Endpoints:

- `GET /api/health`
- `POST /api/scan`
- `GET /api/assessments/{assessment_id}`
