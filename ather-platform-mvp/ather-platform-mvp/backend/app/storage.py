import json
import os
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.getenv('DATA_DIR', './data'))
ASSESSMENTS_DIR = DATA_DIR / 'assessments'

def ensure_dirs() -> None:
    ASSESSMENTS_DIR.mkdir(parents=True, exist_ok=True)

def save_assessment(assessment_id: str, payload: dict[str, Any]) -> None:
    ensure_dirs()
    path = ASSESSMENTS_DIR / f'{assessment_id}.json'
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

def load_assessment(assessment_id: str) -> dict[str, Any] | None:
    path = ASSESSMENTS_DIR / f'{assessment_id}.json'
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding='utf-8'))
