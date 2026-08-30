import React from 'react';

// Badge component
export function Badge({ type, children, size = 'md' }) {
  const styles = {
    allow: { color: '#10b981', background: 'rgba(16,185,129,0.12)', border: '1px solid rgba(16,185,129,0.2)' },
    redact: { color: 'var(--accent-redact)', background: 'rgba(129,140,248,0.12)', border: '1px solid rgba(129,140,248,0.2)' },
    flag: { color: '#f59e0b', background: 'rgba(245,158,11,0.12)', border: '1px solid rgba(245,158,11,0.2)' },
    block: { color: '#ef4444', background: 'rgba(239,68,68,0.12)', border: '1px solid rgba(239,68,68,0.2)' },
    info: { color: 'var(--text-secondary)', background: 'rgba(168,159,208,0.12)', border: '1px solid rgba(168,159,208,0.2)' },
    high: { color: '#ef4444', background: 'rgba(239,68,68,0.12)', border: '1px solid rgba(239,68,68,0.2)' },
    medium: { color: '#f59e0b', background: 'rgba(245,158,11,0.12)', border: '1px solid rgba(245,158,11,0.2)' },
    low: { color: '#10b981', background: 'rgba(16,185,129,0.12)', border: '1px solid rgba(16,185,129,0.2)' },
    critical: { color: '#ef4444', background: 'rgba(239,68,68,0.15)', border: '1px solid rgba(239,68,68,0.3)' },
    active: { color: '#10b981', background: 'rgba(16,185,129,0.12)', border: '1px solid rgba(16,185,129,0.2)' },
    inactive: { color: 'var(--accent-badge-inactive)', background: 'rgba(107,97,143,0.12)', border: '1px solid rgba(107,97,143,0.2)' },
  };
  const s = styles[type?.toLowerCase()] || styles.info;
  return (
    <span style={{
      ...s,
      display: 'inline-flex',
      alignItems: 'center',
      padding: size === 'sm' ? '2px 8px' : '3px 10px',
      borderRadius: 9999,
      fontSize: size === 'sm' ? 11 : 12,
      fontWeight: 600,
      letterSpacing: '0.03em',
      textTransform: 'uppercase',
      gap: 4,
      whiteSpace: 'nowrap',
    }}>
      {children}
    </span>
  );
}

// Card component
export function Card({ children, style, className, onClick, glow }) {
  return (
    <div
      onClick={onClick}
      className={className}
      style={{
        background: 'rgba(252,242,252,0.85)',
        backdropFilter: 'blur(20px)',
        border: `1px solid ${glow ? 'rgba(168,0,232,0.35)' : 'rgba(168,0,232,0.16)'}`,
        borderRadius: 14,
        padding: 24,
        boxShadow: glow ? '0 0 32px rgba(168,0,232,0.15)' : '0 4px 24px rgba(54,26,72,0.10)',
        transition: 'all 0.2s ease',
        cursor: onClick ? 'pointer' : 'default',
        ...style,
      }}
    >
      {children}
    </div>
  );
}

// Stat card
export function StatCard({ title, value, sub, color, trend, icon }) {
  return (
    <Card style={{ position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, background: `radial-gradient(circle at top right, ${color || 'rgba(168,0,232,0.12)'}, transparent 70%)`, borderRadius: 14 }} />
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
        <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{title}</span>
        {icon && <span style={{ fontSize: 18, opacity: 0.7 }}>{icon}</span>}
      </div>
      <div style={{ fontSize: 32, fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em', lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 8 }}>{sub}</div>}
      {trend !== undefined && (
        <div style={{ fontSize: 12, color: trend >= 0 ? 'var(--success)' : 'var(--danger)', marginTop: 4, fontWeight: 500 }}>
          {trend >= 0 ? '↑' : '↓'} {Math.abs(trend)}% vs yesterday
        </div>
      )}
    </Card>
  );
}

// Risk gauge (circular)
export function RiskGauge({ score, size = 80 }) {
  const pct = Math.min(Math.max(score, 0), 1);
  const color = pct >= 0.8 ? '#ef4444' : pct >= 0.6 ? 'var(--accent-risk-orange)' : pct >= 0.3 ? '#f59e0b' : '#10b981';
  const r = (size - 10) / 2;
  const circ = 2 * Math.PI * r;
  const dash = pct * circ;

  return (
    <div style={{ position: 'relative', width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke="rgba(54,26,72,0.06)" strokeWidth={8} />
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke={color} strokeWidth={8}
          strokeDasharray={`${dash} ${circ}`} strokeLinecap="round" style={{ transition: 'stroke-dasharray 0.6s ease, stroke 0.3s ease' }} />
      </svg>
      <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column' }}>
        <span style={{ fontSize: size > 60 ? 16 : 11, fontWeight: 700, color }}>{(pct * 100).toFixed(0)}</span>
        {size > 60 && <span style={{ fontSize: 9, color: 'var(--text-muted)', marginTop: 1 }}>risk</span>}
      </div>
    </div>
  );
}

// Button
export function Button({ children, onClick, variant = 'primary', size = 'md', disabled, loading, style }) {
  const variants = {
    primary: { background: 'var(--primary)', color: '#fff', border: 'none' },
    success: { background: 'var(--success)', color: '#fff', border: 'none' },
    danger: { background: 'var(--danger)', color: '#fff', border: 'none' },
    ghost: { background: 'transparent', color: 'var(--text-primary)', border: '1px solid var(--border)' },
    subtle: { background: 'var(--primary-subtle)', color: 'var(--lilac)', border: '1px solid rgba(168,0,232,0.25)' },
  };
  return (
    <button
      onClick={onClick}
      disabled={disabled || loading}
      style={{
        ...variants[variant],
        padding: size === 'sm' ? '6px 14px' : '10px 20px',
        borderRadius: 8,
        fontSize: size === 'sm' ? 12 : 14,
        fontWeight: 600,
        cursor: (disabled || loading) ? 'not-allowed' : 'pointer',
        opacity: (disabled || loading) ? 0.6 : 1,
        transition: 'all 0.15s ease',
        display: 'inline-flex',
        alignItems: 'center',
        gap: 8,
        fontFamily: 'Inter, sans-serif',
        ...style,
      }}
    >
      {loading && <span className="animate-spin" style={{ width: 14, height: 14, border: '2px solid rgba(54,26,72,0.3)', borderTopColor: '#fff', borderRadius: '50%', display: 'inline-block' }} />}
      {children}
    </button>
  );
}

// Toggle switch
export function Toggle({ checked, onChange, label }) {
  return (
    <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }}>
      <div
        onClick={() => onChange(!checked)}
        style={{
          width: 42, height: 24, borderRadius: 12,
          background: checked ? 'var(--primary)' : 'rgba(54,26,72,0.1)',
          position: 'relative', transition: 'background 0.2s',
          cursor: 'pointer', flexShrink: 0,
          boxShadow: checked ? '0 0 12px rgba(168,0,232,0.4)' : 'none',
        }}
      >
        <div style={{
          width: 18, height: 18, borderRadius: '50%', background: '#fff',
          position: 'absolute', top: 3, left: checked ? 21 : 3,
          transition: 'left 0.2s', boxShadow: '0 1px 4px rgba(54,26,72,0.15)',
        }} />
      </div>
      {label && <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{label}</span>}
    </label>
  );
}

// Skeleton loader
export function Skeleton({ width = '100%', height = 20, style }) {
  return (
    <div style={{
      width, height, borderRadius: 6,
      background: 'linear-gradient(90deg, rgba(168,0,232,0.08) 25%, rgba(168,0,232,0.15) 50%, rgba(168,0,232,0.08) 75%)',
      backgroundSize: '200% 100%',
      animation: 'shimmer 1.5s infinite',
      ...style,
    }} />
  );
}

// Empty state
export function EmptyState({ icon, title, description }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '48px 24px', textAlign: 'center', gap: 16 }}>
      <div style={{ fontSize: 48, opacity: 0.4 }}>{icon}</div>
      <div style={{ fontSize: 18, fontWeight: 600, color: 'var(--text-primary)' }}>{title}</div>
      {description && <div style={{ fontSize: 14, color: 'var(--text-muted)', maxWidth: 320 }}>{description}</div>}
    </div>
  );
}

// Detector badge
export function DetectorBadge({ name, triggered }) {
  const colors = { pii: 'var(--accent-redact)', bias: '#f59e0b', hallucination: 'var(--accent-hallucination)', toxicity: '#ef4444', policy: '#10b981' };
  const c = colors[name] || 'var(--text-secondary)';
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: '2px 8px', borderRadius: 9999, fontSize: 11, fontWeight: 600,
      background: triggered ? `${c}20` : 'rgba(54,26,72,0.05)',
      color: triggered ? c : 'var(--text-muted)',
      border: `1px solid ${triggered ? `${c}40` : 'rgba(54,26,72,0.08)'}`,
    }}>
      {triggered ? '✗' : '✓'} {name}
    </span>
  );
}

// Slider
export function Slider({ value, min = 0, max = 1, step = 0.05, onChange, label }) {
  const pct = ((value - min) / (max - min)) * 100;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {label && <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{label}</span>
        <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--primary-light)', background: 'var(--primary-subtle)', padding: '2px 8px', borderRadius: 4 }}>{value.toFixed(2)}</span>
      </div>}
      <div style={{ position: 'relative', height: 20, display: 'flex', alignItems: 'center' }}>
        <div style={{ position: 'absolute', width: '100%', height: 6, borderRadius: 3, background: 'rgba(54,26,72,0.08)' }}>
          <div style={{ width: `${pct}%`, height: '100%', borderRadius: 3, background: 'var(--primary)', transition: 'width 0.1s' }} />
        </div>
        <input type="range" min={min} max={max} step={step} value={value}
          onChange={e => onChange(parseFloat(e.target.value))}
          style={{ width: '100%', appearance: 'none', background: 'transparent', cursor: 'pointer', position: 'relative', zIndex: 1, margin: 0 }} />
      </div>
    </div>
  );
}

export function formatRelativeTime(ts) {
  const diff = Date.now() - new Date(ts).getTime();
  if (diff < 60000) return 'just now';
  if (diff < 3600000) return `${Math.floor(diff/60000)}m ago`;
  if (diff < 86400000) return `${Math.floor(diff/3600000)}h ago`;
  return `${Math.floor(diff/86400000)}d ago`;
}

export function formatNumber(n) {
  return n?.toLocaleString() ?? '—';
}
