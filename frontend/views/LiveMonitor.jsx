import React, { useEffect, useState, useRef } from 'react';
import { API } from '../api';
import { Badge, DetectorBadge, RiskGauge, formatRelativeTime } from '../components/UI';

const ACTION_COLORS = { ALLOW: '#10b981', REDACT: 'var(--accent-redact)', FLAG: '#f59e0b', BLOCK: '#ef4444' };

function normalizeFeedItem(raw) {
  let detectorResults = {};
  if (raw.detector_results) {
    try { detectorResults = typeof raw.detector_results === 'string' ? JSON.parse(raw.detector_results) : raw.detector_results; } catch {}
  }
  const triggeredDetectors = Object.entries(detectorResults)
    .filter(([, v]) => v && v.triggered === true)
    .map(([name]) => name);
  let metadata = {};
  if (raw.metadata) {
    try { metadata = typeof raw.metadata === 'string' ? JSON.parse(raw.metadata) : raw.metadata; } catch {}
  }
  return {
    ...raw,
    id: raw.id || raw.request_id,
    risk_score: raw.confidence ?? 0,
    timestamp: raw.created_at || '',
    use_case_id: raw.use_case_name || raw.use_case_slug || raw.use_case_id || '',
    user_geography: metadata.user_geography || 'US',
    triggered_detectors: triggeredDetectors,
    response_preview: raw.response_preview || '',
  };
}

function FeedCard({ item }) {
  return (
    <div style={{
      background: 'rgba(252,242,252,0.8)',
      border: `1px solid rgba(168,0,232,0.15)`,
      borderLeft: `3px solid ${ACTION_COLORS[item.action] || '#6366f1'}`,
      borderRadius: 10,
      padding: 16,
      display: 'flex',
      flexDirection: 'column',
      gap: 10,
      animation: 'fadeInUp 0.4s ease-out both',
      transition: 'all 0.2s',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'monospace' }}>{formatRelativeTime(item.timestamp)}</span>
          <Badge type="info" size="sm">{item.use_case_id}</Badge>
          <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>{item.user_geography}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{item.latency_ms?.toFixed(0)}ms</span>
          <Badge type={item.action.toLowerCase()}>{item.action}</Badge>
        </div>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 4 }}>Prompt</div>
          <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{item.prompt_preview}</div>
        </div>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 4 }}>Response</div>
          <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{item.response_preview}</div>
        </div>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {['pii', 'bias', 'hallucination', 'toxicity', 'policy'].map(d => (
            <DetectorBadge key={d} name={d} triggered={item.triggered_detectors?.includes(d)} />
          ))}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Risk</span>
          <div style={{ width: 80, height: 4, borderRadius: 2, background: 'rgba(54,26,72,0.08)', overflow: 'hidden' }}>
            <div style={{
              width: `${item.risk_score * 100}%`, height: '100%', borderRadius: 2,
              background: item.risk_score > 0.7 ? '#ef4444' : item.risk_score > 0.4 ? '#f59e0b' : '#10b981',
              transition: 'width 0.5s ease',
            }} />
          </div>
          <span style={{ fontSize: 11, fontWeight: 600, color: item.risk_score > 0.7 ? '#ef4444' : item.risk_score > 0.4 ? '#f59e0b' : '#10b981' }}>{(item.risk_score * 100).toFixed(0)}%</span>
        </div>
      </div>
    </div>
  );
}

export default function LiveMonitor() {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState('ALL');
  const [paused, setPaused] = useState(false);
  const intervalRef = useRef(null);

  useEffect(() => {
    API.getLiveFeed(20).then(r => setItems((r.items || []).map(normalizeFeedItem))).catch(console.error);
  }, []);

  useEffect(() => {
    if (!paused) {
      intervalRef.current = setInterval(() => {
        API.getLiveFeed(1).then(r => {
          if (r.items?.[0]) {
            const newItem = normalizeFeedItem(r.items[0]);
            setItems(prev => {
              const exists = prev.some(p => p.id === newItem.id);
              if (exists) return prev;
              return [newItem, ...prev].slice(0, 50);
            });
          }
        });
      }, 5000);
    }
    return () => clearInterval(intervalRef.current);
  }, [paused]);

  const normalizedItems = items.map(i => ({ ...i, action: (i.action || '').toUpperCase() }));
  const filtered = filter === 'ALL' ? normalizedItems : normalizedItems.filter(i => i.action === filter);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }} className="animate-fade-in">
      {/* Controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', gap: 8 }}>
          {['ALL', 'ALLOW', 'REDACT', 'FLAG', 'BLOCK'].map(a => (
            <button key={a} onClick={() => setFilter(a)} style={{
              padding: '6px 14px', borderRadius: 8, fontSize: 12, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter, sans-serif',
              background: filter === a ? (a === 'ALL' ? 'var(--primary)' : `${(ACTION_COLORS[a] || '#A800E8')}25`) : 'transparent',
              color: filter === a ? (a === 'ALL' ? '#fff' : ACTION_COLORS[a] || 'var(--lilac)') : 'var(--text-muted)',
              border: `1px solid ${filter === a ? (a === 'ALL' ? 'var(--primary)' : ACTION_COLORS[a] || 'var(--primary)') : 'var(--border)'}`,
              transition: 'all 0.15s',
            }}>{a}</button>
          ))}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            {!paused && <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#10b981', animation: 'pulse 1.5s infinite' }} />}
            <span style={{ fontSize: 12, color: paused ? 'var(--text-muted)' : '#10b981' }}>{paused ? 'Paused' : 'Live'}</span>
          </div>
          <button onClick={() => setPaused(p => !p)} style={{
            padding: '6px 14px', borderRadius: 8, fontSize: 12, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter, sans-serif',
            background: 'transparent', color: 'var(--text-secondary)', border: '1px solid var(--border)',
          }}>{paused ? '▶ Resume' : '⏸ Pause'}</button>
        </div>
      </div>

      {/* Stats row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12 }}>
        {['ALLOW', 'REDACT', 'FLAG', 'BLOCK'].map(a => {
          const count = normalizedItems.filter(i => i.action === a).length;
          return (
            <div key={a} style={{
              padding: '12px 16px', borderRadius: 10,
              background: `${ACTION_COLORS[a]}10`, border: `1px solid ${ACTION_COLORS[a]}30`,
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            }}>
              <Badge type={a.toLowerCase()}>{a}</Badge>
              <span style={{ fontSize: 20, fontWeight: 700, color: ACTION_COLORS[a] }}>{count}</span>
            </div>
          );
        })}
      </div>

      {/* Feed */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {filtered.length === 0 ? (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>No interactions matching filter</div>
        ) : (
          filtered.map(item => <FeedCard key={item.id} item={item} />)
        )}
      </div>
    </div>
  );
}
