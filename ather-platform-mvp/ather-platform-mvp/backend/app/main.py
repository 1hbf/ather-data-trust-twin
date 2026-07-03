import io
import uuid
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from app.ai_engine import assess_dataframe
from app.schemas import AssessmentResult
from app.storage import load_assessment, save_assessment

app = FastAPI(title='Ather Data Trust Twin API', version='0.1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://127.0.0.1:3000'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.get('/api/health')
def health() -> dict[str, str]:
    return {'status': 'ok', 'service': 'Ather Data Trust Twin'}

def read_upload_to_dataframe(upload: UploadFile, content: bytes) -> pd.DataFrame:
    file_name = upload.filename or 'dataset'
    if file_name.lower().endswith('.csv'):
        return pd.read_csv(io.BytesIO(content))
    if file_name.lower().endswith(('.xlsx', '.xls')):
        return pd.read_excel(io.BytesIO(content))
    raise HTTPException(status_code=400, detail='Only CSV and Excel files are supported in this MVP')

@app.post('/api/scan', response_model=AssessmentResult)
async def scan_dataset(file: UploadFile = File(...)) -> AssessmentResult:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail='Uploaded file is empty')
    try:
        df = read_upload_to_dataframe(file, content)
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail='Could not read file encoding') from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f'Could not parse dataset: {exc}') from exc
    if df.empty:
        raise HTTPException(status_code=400, detail='Dataset has no rows')
    assessment_id = str(uuid.uuid4())
    result = assess_dataframe(df, file.filename or 'dataset', assessment_id)
    save_assessment(assessment_id, result)
    return AssessmentResult(**result)

@app.get('/api/assessments/{assessment_id}', response_model=AssessmentResult)
def get_assessment(assessment_id: str) -> AssessmentResult:
    payload = load_assessment(assessment_id)
    if payload is None:
        raise HTTPException(status_code=404, detail='Assessment not found')
    return AssessmentResult(**payload)
