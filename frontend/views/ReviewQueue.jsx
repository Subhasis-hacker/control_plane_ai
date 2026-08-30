import React, { useState, useEffect } from 'react';
import { API } from '../api';
import { Badge, DetectorBadge, RiskGauge, Button, Card, formatRelativeTime } from '../components/UI';
import { useToast } from '../components/Toast';

const SEVERITY_COLORS = { critical: '#ef4444', high: '#f59e0b', medium: '#f59e0b', low: '#10b981' };

function ReviewCard({ item, onDecision, dismissed }) {
  const [expanded, setExpanded] = useState(false);
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const showToast = useToast();

  if (dismissed) return null;

  const handleDecision = async (decision) => {
    setSubmitting(true);
    try {
      await API.submitReview(item.audit_id, decision, notes);
      onDecision(item.audit_id, decision, notes);
      showToast(`Review submitted: ${decision.replace('_', ' ')}`, 'success');
    } catch (error) {
      console.error(error);
    } finally {
      setSubmitting(false);
    }
  };

  const riskColor = item.risk_score >= 0.7 ? '#ef4444' : item.risk_score >= 0.4 ? '#f59e0b' : '#10b981';

  return (
    <Card style={{ borderLeft: `3px solid ${riskColor}`, padding: 0, overflow: 'hidden', transition: 'all 0.3s ease' }}>
      {/* Header */}
      <div style={{ padding: '16px 20px', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
        onClick={() => setExpanded(e => !e)}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <RiskGauge score={item.risk_score} size={52} />
          <div>
            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 4 }}>
              {item.use_case_id.replace(/-/g,' ').replace(/\b\w/g,l=>l.toUpperCase())}
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Badge type={item.action.toLowerCase()}>{item.action}</Badge>
              <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>🌍 {item.user_geography}</span>
              <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{formatRelativeTime(item.timestamp)}</span>
              {item.policy_id && <Badge type="info" size="sm">{item.policy_id}</Badge>}
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ display: 'flex', gap: 6 }}>
            {item.triggered_detectors.map(d => <DetectorBadge key={d} name={d} triggered />)}
          </div>
          <span style={{ fontSize: 16, color: 'var(--text-muted)', transition: 'transform 0.2s', transform: expanded ? 'rotate(180deg)' : 'none' }}>▾</span>
        </div>
      </div>

      {/* Expanded */}
      {expanded && (
        <div style={{ padding: '0 20px 20px', borderTop: '1px solid rgba(168,0,232,0.12)' }}>
          <div style={{ paddingTop: 16, display: 'flex', flexDirection: 'column', gap: 16 }}>
            {/* Rationale */}
            <div style={{ padding: 14, borderRadius: 8, background: 'rgba(168,0,232,0.08)', border: '1px solid rgba(168,0,232,0.15)', fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>
              <span style={{ fontWeight: 600, color: 'var(--primary-light)' }}>Rationale: </span>{item.decision_rationale}
            </div>

            {/* Prompt / Response */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 8 }}>Original Prompt</div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.7, padding: 12, borderRadius: 8, background: 'rgba(54,26,72,0.03)', border: '1px solid rgba(54,26,72,0.06)', maxHeight: 120, overflowY: 'auto' }}>{item.prompt}</div>
              </div>
              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 8 }}>AI Response</div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.7, padding: 12, borderRadius: 8, background: 'rgba(54,26,72,0.03)', border: '1px solid rgba(54,26,72,0.06)', maxHeight: 120, overflowY: 'auto' }}>{item.response}</div>
              </div>
            </div>

            {/* Detector results */}
            <div>
              <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 10 }}>Detector Analysis</div>
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                {Object.entries(item.detector_results).map(([name, result]) => (
                  <div key={name} style={{
                    padding: '10px 14px', borderRadius: 8, flex: '1 1 140px',
                    background: result.triggered ? 'rgba(239,68,68,0.08)' : 'rgba(54,26,72,0.03)',
                    border: `1px solid ${result.triggered ? 'rgba(239,68,68,0.25)' : 'rgba(54,26,72,0.06)'}`,
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                      <span style={{ fontSize: 12, fontWeight: 600, color: result.triggered ? '#ef4444' : 'var(--text-secondary)' }}>{name.toUpperCase()}</span>
                      <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{((result.score || result.confidence_score || 0) * 100).toFixed(0)}%</span>
                    </div>
                    {result.triggered && (result.findings || (result.matches || []).map(m => ({ text_span: m }))).map((f, i) => (
                      <div key={i} style={{ fontSize: 11, color: '#f59e0b', marginBottom: 2 }}>
                        {typeof f === 'string'
                          ? `⚠ ${f}`
                          : `⚠ ${f.finding_type || f.type || 'match'}: "${(f.text_span || '').substring(0, 30)}"`}
                      </div>
                    ))}
                    {!result.triggered && <div style={{ fontSize: 11, color: '#10b981' }}>✓ No issues found</div>}
                  </div>
                ))}
              </div>
            </div>

            {/* Notes & actions */}
            <div>
              <textarea
                value={notes}
                onChange={e => setNotes(e.target.value)}
                placeholder="Add reviewer notes (optional)..."
                style={{
                  width: '100%', minHeight: 60, padding: 12, borderRadius: 8,
                  background: 'rgba(54,26,72,0.04)', border: '1px solid rgba(168,0,232,0.2)',
                  color: 'var(--text-primary)', fontSize: 13, resize: 'vertical', fontFamily: 'Inter, sans-serif',
                  outline: 'none', marginBottom: 12,
                }}
              />
              <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
                <Button variant="ghost" size="sm" onClick={() => handleDecision('false_positive')} loading={submitting}>False Positive</Button>
                <Button variant="ghost" size="sm" onClick={() => handleDecision('needs_escalation')} loading={submitting}>Escalate</Button>
                <Button variant="danger" size="sm" onClick={() => handleDecision('correct_block')} loading={submitting}>Confirm Block</Button>
                <Button variant="success" size="sm" onClick={() => handleDecision('correct_flag')} loading={submitting}>Confirm Flag</Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}

function normalizeReviewItem(raw) {
  let detectorResults = {};
  if (raw.detector_results) {
    try {
      detectorResults = typeof raw.detector_results === 'string' ? JSON.parse(raw.detector_results) : raw.detector_results;
    } catch { detectorResults = {}; }
  }
  const triggeredDetectors = Object.entries(detectorResults)
    .filter(([, v]) => v && v.triggered === true)
    .map(([name]) => name);
  let metadata = {};
  if (raw.metadata) {
    try {
      metadata = typeof raw.metadata === 'string' ? JSON.parse(raw.metadata) : raw.metadata;
    } catch { metadata = {}; }
  }
  return {
    ...raw,
    audit_id: raw.id || raw.audit_id,
    risk_score: raw.confidence ?? raw.risk_score ?? 0,
    prompt: raw.prompt_preview || raw.prompt || '',
    response: raw.response_preview || raw.response || '',
    timestamp: raw.created_at || raw.timestamp || '',
    use_case_id: raw.use_case_name || raw.use_case_slug || raw.use_case_id || '',
    user_geography: metadata.user_geography || raw.user_geography || 'US',
    decision_rationale: raw.decision_rationale || `${raw.action?.toUpperCase() || 'FLAG'}: Risk level ${raw.risk_level || 'unknown'} — confidence ${(raw.confidence ?? 0).toFixed(0)}%`,
    triggered_detectors: triggeredDetectors,
    detector_results: detectorResults,
  };
}

export default function ReviewQueue({ onReviewCountChange }) {
  const [reviews, setReviews] = useState([]);
  const [dismissed, setDismissed] = useState(new Set());

  useEffect(() => {
    API.getPendingReviews().then(r => {
      setReviews((r.items || []).map(normalizeReviewItem));
    }).catch(console.error);
  }, []);

  const handleDecision = (auditId) => {
    setDismissed(prev => new Set([...prev, auditId]));
    const remaining = reviews.filter(r => r.audit_id !== auditId && !dismissed.has(r.audit_id)).length - 1;
    onReviewCountChange?.(Math.max(0, remaining));
  };

  const active = reviews.filter(r => !dismissed.has(r.audit_id));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }} className="animate-fade-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontSize: 22, fontWeight: 800, color: 'var(--text-primary)' }}>{active.length}</span>
          <span style={{ fontSize: 14, color: 'var(--text-muted)' }}>items pending review</span>
        </div>
        {active.length === 0 && (
          <div style={{ fontSize: 12, color: '#10b981', display: 'flex', alignItems: 'center', gap: 6 }}>
            <span>✓</span> All clear
          </div>
        )}
      </div>

      {active.length === 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '60px 24px', gap: 16, textAlign: 'center' }}>
          <div style={{ fontSize: 52 }}>✅</div>
          <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--text-primary)' }}>All clear!</div>
          <div style={{ fontSize: 14, color: 'var(--text-muted)' }}>No items pending review. The queue is empty.</div>
        </div>
      )}

      {reviews.map(item => (
        <ReviewCard key={item.audit_id} item={item} onDecision={handleDecision} dismissed={dismissed.has(item.audit_id)} />
      ))}
    </div>
  );
}
