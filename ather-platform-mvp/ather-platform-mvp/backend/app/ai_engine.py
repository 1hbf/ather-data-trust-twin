import re
from dataclasses import dataclass
from typing import Any
import pandas as pd

DIRECT_IDENTIFIER_PATTERNS = {
    'national_id': r'(^|_|\s)(national|nid|id_number|iqama|ssn|identity)(_|$|\s)',
    'email': r'(^|_|\s)(email|mail)(_|$|\s)',
    'phone': r'(^|_|\s)(phone|mobile|tel|contact)(_|$|\s)',
    'name': r'(^|_|\s)(name|full_name|first_name|last_name|arabic_name)(_|$|\s)',
    'address': r'(^|_|\s)(address|street|district|building)(_|$|\s)',
}

QUASI_IDENTIFIER_PATTERNS = {
    'age': r'(^|_|\s)(age|birth|dob|date_of_birth)(_|$|\s)',
    'city': r'(^|_|\s)(city|region|area|location|zip|postal)(_|$|\s)',
    'gender': r'(^|_|\s)(gender|sex)(_|$|\s)',
    'nationality': r'(^|_|\s)(nationality|country)(_|$|\s)',
    'job': r'(^|_|\s)(job|occupation|role|department)(_|$|\s)',
}

SENSITIVE_PATTERNS = {
    'health': r'(^|_|\s)(health|diagnosis|disease|condition|medical|medication|disability|epilepsy|seizure)(_|$|\s)',
    'financial': r'(^|_|\s)(salary|income|iban|bank|payment|card|credit|loan|debt)(_|$|\s)',
    'biometric': r'(^|_|\s)(fingerprint|face|voice|biometric)(_|$|\s)',
    'education': r'(^|_|\s)(grade|gpa|student|school|university)(_|$|\s)',
    'service': r'(^|_|\s)(beneficiary|service|case|request|support)(_|$|\s)',
}

VALUE_PATTERNS = {
    'email': re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    'phone': re.compile(r'^(\+?\d[\d\s\-]{7,}\d)$'),
    'national_id': re.compile(r'^\d{10}$'),
}

@dataclass
class ColumnSignal:
    column: str
    classification: str
    reasons: list[str]
    direct_identifier: bool
    quasi_identifier: bool
    sensitive_category: bool
    missing_rate: float
    uniqueness_rate: float

def normalize_column(column: str) -> str:
    return str(column).strip().lower().replace('-', '_')

def match_patterns(column: str, patterns: dict[str, str]) -> list[str]:
    normalized = normalize_column(column)
    return [label for label, pattern in patterns.items() if re.search(pattern, normalized)]

def value_signal(series: pd.Series) -> list[str]:
    sample = series.dropna().astype(str).head(100).tolist()
    if not sample:
        return []
    signals = []
    for label, pattern in VALUE_PATTERNS.items():
        hits = sum(1 for value in sample if pattern.match(value.strip()))
        if hits / max(len(sample), 1) >= 0.5:
            signals.append(label)
    return signals

def classify_fields(df: pd.DataFrame) -> list[ColumnSignal]:
    rows = max(len(df), 1)
    results = []
    for column in df.columns:
        series = df[column]
        direct = match_patterns(column, DIRECT_IDENTIFIER_PATTERNS)
        quasi = match_patterns(column, QUASI_IDENTIFIER_PATTERNS)
        sensitive = match_patterns(column, SENSITIVE_PATTERNS)
        values = value_signal(series)
        reasons = []
        reasons.extend([f'Column name suggests direct identifier: {x}' for x in direct])
        reasons.extend([f'Column name suggests quasi identifier: {x}' for x in quasi])
        reasons.extend([f'Column name suggests sensitive category: {x}' for x in sensitive])
        reasons.extend([f'Sample values match pattern: {x}' for x in values])
        direct_identifier = bool(direct) or any(x in {'email', 'phone', 'national_id'} for x in values)
        quasi_identifier = bool(quasi)
        sensitive_category = bool(sensitive)
        uniqueness_rate = float(series.nunique(dropna=True) / rows)
        missing_rate = float(series.isna().mean())
        if direct_identifier:
            classification = 'Highly Restricted'
        elif sensitive_category:
            classification = 'Sensitive'
        elif quasi_identifier:
            classification = 'Confidential'
        else:
            classification = 'Public'
        if uniqueness_rate > 0.9 and df[column].dtype == 'object' and classification == 'Public':
            classification = 'Confidential'
            reasons.append('High uniqueness may identify individuals when linked with other fields')
            quasi_identifier = True
        results.append(ColumnSignal(str(column), classification, reasons or ['No clear sensitive signal found'], direct_identifier, quasi_identifier, sensitive_category, round(missing_rate, 4), round(uniqueness_rate, 4)))
    return results

def detect_quality_issues(df: pd.DataFrame) -> list[dict[str, Any]]:
    issues = []
    duplicate_count = int(df.duplicated().sum())
    if duplicate_count > 0:
        rate = duplicate_count / max(len(df), 1)
        issues.append({'type': 'duplicates', 'severity': 'high' if rate > 0.1 else 'medium', 'message': f'{duplicate_count} duplicate rows found', 'affected_columns': []})
    missing_rates = df.isna().mean().sort_values(ascending=False)
    high_missing = [str(col) for col, rate in missing_rates.items() if rate >= 0.2]
    if high_missing:
        issues.append({'type': 'missing_values', 'severity': 'high', 'message': 'Columns with 20% or more missing values reduce trust and AI readiness', 'affected_columns': high_missing})
    medium_missing = [str(col) for col, rate in missing_rates.items() if 0.05 <= rate < 0.2]
    if medium_missing:
        issues.append({'type': 'missing_values', 'severity': 'medium', 'message': 'Columns with 5% to 20% missing values need review', 'affected_columns': medium_missing})
    object_cols = df.select_dtypes(include=['object']).columns
    inconsistent_cols = []
    for col in object_cols:
        values = df[col].dropna().astype(str).head(500)
        trimmed_diff = sum(1 for x in values if x != x.strip())
        casing_groups = values.str.lower().nunique()
        original_groups = values.nunique()
        if trimmed_diff > 0 or original_groups > casing_groups:
            inconsistent_cols.append(str(col))
    if inconsistent_cols:
        issues.append({'type': 'format_consistency', 'severity': 'medium', 'message': 'Text formatting or casing inconsistencies detected', 'affected_columns': inconsistent_cols})
    return issues

def score_quality(df: pd.DataFrame, issues: list[dict[str, Any]]) -> int:
    score = 100
    duplicate_rate = float(df.duplicated().mean()) if len(df) else 0
    missing_rate = float(df.isna().mean().mean()) if len(df.columns) else 0
    score -= int(duplicate_rate * 35)
    score -= int(missing_rate * 45)
    for issue in issues:
        score -= 10 if issue['severity'] == 'high' else 5
    return max(0, min(100, score))

def score_privacy(fields: list[ColumnSignal]) -> int:
    risk = 0
    direct_count = sum(1 for f in fields if f.direct_identifier)
    quasi_count = sum(1 for f in fields if f.quasi_identifier)
    sensitive_count = sum(1 for f in fields if f.sensitive_category)
    risk += direct_count * 18 + quasi_count * 10 + sensitive_count * 16
    if quasi_count >= 2 and sensitive_count >= 1:
        risk += 20
    if direct_count >= 1 and sensitive_count >= 1:
        risk += 18
    return max(0, min(100, risk))

def score_ai_readiness(quality_score: int, privacy_risk: int, df: pd.DataFrame, fields: list[ColumnSignal]) -> int:
    score = quality_score - int(privacy_risk * 0.35)
    if len(df) < 100: score -= 10
    if len(df.columns) < 3: score -= 10
    if any(f.direct_identifier for f in fields): score -= 10
    return max(0, min(100, score))

def score_open_data_readiness(quality_score: int, privacy_risk: int, fields: list[ColumnSignal]) -> int:
    score = quality_score - int(privacy_risk * 0.7)
    if any(f.direct_identifier for f in fields): score -= 25
    if any(f.sensitive_category for f in fields): score -= 20
    return max(0, min(100, score))

def build_recommendations(fields: list[ColumnSignal], issues: list[dict[str, Any]]) -> list[dict[str, str]]:
    recommendations = []
    if any(f.direct_identifier for f in fields):
        recommendations.append({'priority': 'high', 'action': 'Mask or remove direct identifiers before AI training or open publishing', 'reason': 'Direct identifiers create high privacy and compliance risk'})
    quasi_count = sum(1 for f in fields if f.quasi_identifier)
    sensitive_count = sum(1 for f in fields if f.sensitive_category)
    if quasi_count >= 2 and sensitive_count >= 1:
        recommendations.append({'priority': 'high', 'action': 'Aggregate quasi-identifiers and review re-identification risk', 'reason': 'Combined fields can identify individuals even when names are removed'})
    for issue in issues:
        if issue['type'] == 'missing_values':
            recommendations.append({'priority': issue['severity'], 'action': 'Fix missing values or exclude weak fields from AI training', 'reason': issue['message']})
        elif issue['type'] == 'duplicates':
            recommendations.append({'priority': issue['severity'], 'action': 'Deduplicate records before reporting or model training', 'reason': issue['message']})
        elif issue['type'] == 'format_consistency':
            recommendations.append({'priority': 'medium', 'action': 'Standardize text values, casing, and naming formats', 'reason': issue['message']})
    if not recommendations:
        recommendations.append({'priority': 'low', 'action': 'Proceed with governance review and keep the assessment evidence', 'reason': 'No major automated risk was detected'})
    return recommendations

def build_lineage(file_name: str, df: pd.DataFrame) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    nodes = [
        {'id': 'source_file', 'label': file_name, 'type': 'source'},
        {'id': 'profiling', 'label': 'Schema & Quality Profiling', 'type': 'process'},
        {'id': 'classification', 'label': 'Sensitivity Classification', 'type': 'process'},
        {'id': 'readiness', 'label': 'AI & Open Data Readiness Gate', 'type': 'decision'},
        {'id': 'report', 'label': 'Governance Evidence Report', 'type': 'output'},
    ]
    for column in df.columns[:25]:
        nodes.append({'id': f'field_{column}', 'label': str(column), 'type': 'field'})
    edges = [
        {'source': 'source_file', 'target': 'profiling', 'label': 'uploaded to'},
        {'source': 'profiling', 'target': 'classification', 'label': 'profile feeds'},
        {'source': 'classification', 'target': 'readiness', 'label': 'risk signals'},
        {'source': 'readiness', 'target': 'report', 'label': 'decision evidence'},
    ]
    for column in df.columns[:25]:
        edges.append({'source': 'source_file', 'target': f'field_{column}', 'label': 'contains'})
        edges.append({'source': f'field_{column}', 'target': 'classification', 'label': 'classified by'})
    return nodes, edges

def decision_label(ai_readiness: int, open_readiness: int, privacy_risk: int, quality_score: int) -> tuple[str, str]:
    if privacy_risk >= 75 or quality_score < 45:
        return 'Blocked', 'High privacy risk or weak data quality prevents safe use'
    if ai_readiness >= 75 and open_readiness >= 70 and privacy_risk < 45:
        return 'Ready', 'Dataset passes automated quality, privacy, and readiness checks'
    return 'Needs Remediation', 'Dataset can be useful after fixing quality or privacy risks'

def generate_report(file_name: str, rows: int, columns: int, quality_score: int, privacy_risk: int, ai_readiness: int, open_readiness: int, decision: str, reason: str, fields: list[ColumnSignal], issues: list[dict[str, Any]], recommendations: list[dict[str, str]]) -> str:
    restricted = [f.column for f in fields if f.classification in {'Highly Restricted', 'Sensitive'}]
    issue_lines = '\n'.join(f"- {i['severity'].upper()}: {i['message']}" for i in issues) or '- No major quality issue detected'
    recommendation_lines = '\n'.join(f"- {r['priority'].upper()}: {r['action']} — {r['reason']}" for r in recommendations)
    return f'''Ather Governance Assessment Report

Dataset: {file_name}
Rows: {rows}
Columns: {columns}

Scores
Quality Score: {quality_score}/100
Privacy Risk: {privacy_risk}/100
AI Readiness: {ai_readiness}/100
Open Data Readiness: {open_readiness}/100

Decision: {decision}
Reason: {reason}

Restricted or Sensitive Fields
{', '.join(restricted) if restricted else 'None detected'}

Quality Issues
{issue_lines}

Recommended Remediation
{recommendation_lines}

Evidence Note
This report is an automated first-pass governance assessment. Final approval should be reviewed by the data owner, compliance owner, and AI/product owner before production use.
'''

def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    return {
        'rows': int(len(df)),
        'columns': int(len(df.columns)),
        'column_names': [str(c) for c in df.columns],
        'missing_by_column': {str(k): round(float(v), 4) for k, v in df.isna().mean().to_dict().items()},
        'duplicate_rows': int(df.duplicated().sum()),
        'dtypes': {str(k): str(v) for k, v in df.dtypes.astype(str).to_dict().items()},
    }

def assess_dataframe(df: pd.DataFrame, file_name: str, assessment_id: str) -> dict[str, Any]:
    fields = classify_fields(df)
    issues = detect_quality_issues(df)
    quality_score = score_quality(df, issues)
    privacy_risk = score_privacy(fields)
    ai_readiness = score_ai_readiness(quality_score, privacy_risk, df, fields)
    open_readiness = score_open_data_readiness(quality_score, privacy_risk, fields)
    decision, reason = decision_label(ai_readiness, open_readiness, privacy_risk, quality_score)
    recommendations = build_recommendations(fields, issues)
    nodes, edges = build_lineage(file_name, df)
    report = generate_report(file_name, int(len(df)), int(len(df.columns)), quality_score, privacy_risk, ai_readiness, open_readiness, decision, reason, fields, issues, recommendations)
    return {
        'assessment_id': assessment_id,
        'file_name': file_name,
        'rows': int(len(df)),
        'columns': int(len(df.columns)),
        'quality_score': quality_score,
        'privacy_risk_score': privacy_risk,
        'ai_readiness_score': ai_readiness,
        'open_data_readiness_score': open_readiness,
        'decision': decision,
        'decision_reason': reason,
        'fields': [f.__dict__ for f in fields],
        'quality_issues': issues,
        'recommendations': recommendations,
        'lineage_nodes': nodes,
        'lineage_edges': edges,
        'report': report,
        'raw_profile': profile_dataframe(df),
    }
