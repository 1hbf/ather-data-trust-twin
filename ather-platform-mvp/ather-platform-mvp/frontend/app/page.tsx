'use client';

import { useMemo, useState } from 'react';
import { Brain, Database, FileWarning, Network, ShieldCheck, Upload } from 'lucide-react';

type FieldClassification = { column: string; classification: string; reasons: string[]; direct_identifier: boolean; quasi_identifier: boolean; sensitive_category: boolean; missing_rate: number; uniqueness_rate: number; };
type QualityIssue = { type: string; severity: string; message: string; affected_columns: string[]; };
type Recommendation = { priority: string; action: string; reason: string; };
type Assessment = { assessment_id: string; file_name: string; rows: number; columns: number; quality_score: number; privacy_risk_score: number; ai_readiness_score: number; open_data_readiness_score: number; decision: string; decision_reason: string; fields: FieldClassification[]; quality_issues: QualityIssue[]; recommendations: Recommendation[]; report: string; };

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

function scoreClass(score: number, reverse = false) {
  const value = reverse ? 100 - score : score;
  if (value >= 75) return 'good';
  if (value >= 50) return 'warn';
  return 'bad';
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const restrictedFields = useMemo(() => {
    if (!assessment) return [];
    return assessment.fields.filter((field) => ['Highly Restricted', 'Sensitive'].includes(field.classification));
  }, [assessment]);

  async function scanDataset() {
    if (!file) { setError('Upload a CSV or Excel dataset first'); return; }
    setLoading(true); setError(''); setAssessment(null);
    const form = new FormData(); form.append('file', file);
    try {
      const response = await fetch(`${API_BASE}/api/scan`, { method: 'POST', body: form });
      if (!response.ok) { const payload = await response.json(); throw new Error(payload.detail || 'Scan failed'); }
      setAssessment(await response.json());
    } catch (err) { setError(err instanceof Error ? err.message : 'Unexpected error'); }
    finally { setLoading(false); }
  }

  function downloadReport() {
    if (!assessment) return;
    const blob = new Blob([assessment.report], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `ather-report-${assessment.assessment_id}.txt`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main>
      <section className="hero">
        <div>
          <div className="eyebrow">Data Governance Challenge</div>
          <h1>Ather Data Trust Twin</h1>
          <p>Upload a dataset, classify sensitive fields, detect quality issues, infer a lineage layer, and receive an AI and open data readiness decision.</p>
          <div className="actions">
            <label className="uploadBox">
              <Upload size={18} />
              <span>{file ? file.name : 'Choose CSV or Excel file'}</span>
              <input type="file" accept=".csv,.xlsx,.xls" onChange={(event) => setFile(event.target.files?.[0] || null)} />
            </label>
            <button onClick={scanDataset} disabled={loading}>{loading ? 'Scanning...' : 'Run Governance Scan'}</button>
          </div>
          {error && <div className="error">{error}</div>}
        </div>
        <div className="heroCard"><div className="orb"><Brain size={42} /></div><h3>Responsible AI Readiness</h3><p>Governed data, explainable risk, clear decision.</p></div>
      </section>

      {!assessment && <section className="grid four">
        <Feature icon={<Database />} title="Quality Scan" text="Completeness, duplicates, formats, and freshness signals." />
        <Feature icon={<ShieldCheck />} title="Privacy Scan" text="Direct identifiers, quasi-identifiers, sensitive fields, and linkage risk." />
        <Feature icon={<Network />} title="Lineage Layer" text="Source-to-field-to-decision evidence map for governance review." />
        <Feature icon={<FileWarning />} title="Decision Gate" text="Ready, needs remediation, or blocked." />
      </section>}

      {assessment && <>
        <section className="summary">
          <div><span>Dataset</span><strong>{assessment.file_name}</strong><small>{assessment.rows} rows, {assessment.columns} columns</small></div>
          <div><span>Decision</span><strong>{assessment.decision}</strong><small>{assessment.decision_reason}</small></div>
          <button onClick={downloadReport}>Export Report</button>
        </section>
        <section className="scoreGrid">
          <ScoreCard title="Quality Score" score={assessment.quality_score} />
          <ScoreCard title="Privacy Risk" score={assessment.privacy_risk_score} reverse />
          <ScoreCard title="AI Readiness" score={assessment.ai_readiness_score} />
          <ScoreCard title="Open Data Readiness" score={assessment.open_data_readiness_score} />
        </section>
        <section className="panel">
          <h2>Sensitive Field Classification</h2>
          <div className="table">
            <div className="row head"><span>Column</span><span>Classification</span><span>Missing</span><span>Uniqueness</span></div>
            {assessment.fields.map((field) => <div className="row" key={field.column}><span>{field.column}</span><span className={`badge ${field.classification.toLowerCase().replaceAll(' ', '-')}`}>{field.classification}</span><span>{Math.round(field.missing_rate * 100)}%</span><span>{Math.round(field.uniqueness_rate * 100)}%</span></div>)}
          </div>
        </section>
        <section className="grid two">
          <div className="panel"><h2>Quality Issues</h2>{assessment.quality_issues.length === 0 ? <p>No major quality issues detected.</p> : assessment.quality_issues.map((issue, index) => <div className="item" key={index}><strong>{issue.severity.toUpperCase()} · {issue.type}</strong><p>{issue.message}</p>{issue.affected_columns.length > 0 && <small>{issue.affected_columns.join(', ')}</small>}</div>)}</div>
          <div className="panel"><h2>Recommended Remediation</h2>{assessment.recommendations.map((recommendation, index) => <div className="item" key={index}><strong>{recommendation.priority.toUpperCase()} · {recommendation.action}</strong><p>{recommendation.reason}</p></div>)}</div>
        </section>
        <section className="panel"><h2>Risk Summary</h2><p>{restrictedFields.length > 0 ? `Restricted or sensitive fields detected: ${restrictedFields.map((field) => field.column).join(', ')}.` : 'No restricted or sensitive fields detected by the automated scan.'}</p></section>
      </>}
    </main>
  );
}

function Feature({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return <div className="feature"><div className="icon">{icon}</div><h3>{title}</h3><p>{text}</p></div>;
}

function ScoreCard({ title, score, reverse = false }: { title: string; score: number; reverse?: boolean }) {
  return <div className={`score ${scoreClass(score, reverse)}`}><span>{title}</span><strong>{score}</strong><small>/100</small></div>;
}
