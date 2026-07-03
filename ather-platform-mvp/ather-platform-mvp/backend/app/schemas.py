from pydantic import BaseModel
from typing import Any

class FieldClassification(BaseModel):
    column: str
    classification: str
    reasons: list[str]
    direct_identifier: bool
    quasi_identifier: bool
    sensitive_category: bool
    missing_rate: float
    uniqueness_rate: float

class QualityIssue(BaseModel):
    type: str
    severity: str
    message: str
    affected_columns: list[str] = []

class Recommendation(BaseModel):
    priority: str
    action: str
    reason: str

class LineageNode(BaseModel):
    id: str
    label: str
    type: str

class LineageEdge(BaseModel):
    source: str
    target: str
    label: str

class AssessmentResult(BaseModel):
    assessment_id: str
    file_name: str
    rows: int
    columns: int
    quality_score: int
    privacy_risk_score: int
    ai_readiness_score: int
    open_data_readiness_score: int
    decision: str
    decision_reason: str
    fields: list[FieldClassification]
    quality_issues: list[QualityIssue]
    recommendations: list[Recommendation]
    lineage_nodes: list[LineageNode]
    lineage_edges: list[LineageEdge]
    report: str
    raw_profile: dict[str, Any]
