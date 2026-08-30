import React, { useEffect, useState } from 'react';
import { RadialBarChart, RadialBar, PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { API } from '../api';
import { Card, StatCard, Badge, RiskGauge, formatRelativeTime, formatNumber } from '../components/UI';

const ACTION_COLORS = { ALLOW: '#10b981', REDACT: 'var(--accent-redact)', FLAG: '#f59e0b', BLOCK: '#ef4444' };

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: 'rgba(252,242,252,0.97)', border: '1px solid rgba(168,0,232,0.3)', borderRadius: 8, padding: '10px 14px' }}>
      {payload.map((p, i) => (
        <div key={i} style={{ fontSize: 12, color: p.color, fontWeight: 600 }}>{p.name}: {typeof p.value === 'number' ? p.value.toLocaleString() : p.value}</div>
      ))}
    </div>
  );
}

export default function Overview() {
  const [data, setData] = useState(null);

  useEffect(() => {
    API.getDashboardOverview().then(setData).catch(console.error);
  }, []);

  if (!data) return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 20 }}>
      {[...Array(4)].map((_, i) => (
        <div key={i} style={{ height: 120, borderRadius: 14, background: 'linear-gradient(90deg, rgba(168,0,232,0.08) 25%, rgba(168,0,232,0.15) 50%, rgba(168,0,232,0.08) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
      ))}
    </div>
  );

  const distData = Object.entries(data.action_distribution).map(([name, value]) => ({ name, value }));
  const detectorData = Object.entries(data.detector_trigger_rates).map(([name, rate]) => ({ name: name.charAt(0).toUpperCase() + name.slice(1), rate }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }} className="animate-fade-in">
      {/* Stat cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 20 }}>
        <Card style={{ position: 'relative', overflow: 'hidden' }}>
          <div style={{ position: 'absolute', top: 0, right: 0, width: 100, height: 100, background: 'radial-gradient(circle at top right, rgba(16,185,129,0.12), transparent 70%)', borderRadius: 14 }} />
          <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 16 }}>Trust Score</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
            <RiskGauge score={1 - data.trust_score / 100} size={80} />
            <div>
              <div style={{ fontSize: 36, fontWeight: 800, color: '#10b981', letterSpacing: '-0.02em', lineHeight: 1 }}>{data.trust_score}</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>/ 100 points</div>
            </div>
          </div>
        </Card>
        <StatCard title="Total Interactions" value={formatNumber(data.total_interactions)} sub="Last 24 hours" color="rgba(168,0,232,0.12)" trend={4.2} />
        <StatCard title="Detection Rate" value={`${data.detection_rate}%`} sub="Of all interactions" color="rgba(245,158,11,0.1)" trend={-1.8} />
        <StatCard title="Avg Latency" value={`${data.avg_latency_ms}ms`} sub={`P99: 456ms`} color="rgba(129,140,248,0.1)" trend={-3.1} />
      </div>

      {/* Charts row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
        {/* Action distribution donut */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Action Distribution</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
            <ResponsiveContainer width={180} height={180}>
              <PieChart>
                <Pie data={distData} cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={3} dataKey="value">
                  {distData.map((entry, i) => <Cell key={i} fill={ACTION_COLORS[entry.name]} />)}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, flex: 1 }}>
              {distData.map(({ name, value }) => (
                <div key={name} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <div style={{ width: 8, height: 8, borderRadius: '50%', background: ACTION_COLORS[name], boxShadow: `0 0 6px ${ACTION_COLORS[name]}80` }} />
                    <Badge type={name.toLowerCase()} size="sm">{name}</Badge>
                  </div>
                  <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>{value.toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>

        {/* Detector trigger rates */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Detector Trigger Rates (%)</div>
          <ResponsiveContainer width="100%" height={170}>
            <BarChart data={detectorData} layout="vertical" margin={{ left: 0, right: 20 }}>
              <XAxis type="number" domain={[0, 12]} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} width={90} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="rate" radius={[0, 4, 4, 0]} name="Trigger Rate (%)">
                {detectorData.map((entry, i) => {
                  const colors = ['var(--accent-redact)', '#f59e0b', 'var(--accent-hallucination)', '#ef4444', '#10b981'];
                  return <Cell key={i} fill={colors[i]} />;
                })}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Use case cards */}
      <div>
        <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 16 }}>Use Case Breakdown</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 16 }}>
          {data.use_case_summaries.map(uc => {
            const total = Object.values(uc.actions).reduce((a, b) => a + b, 0);
            return (
              <Card key={uc.id} style={{ padding: 20 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 14 }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>{uc.name}</div>
                  <Badge type={uc.risk_level}>{uc.risk_level}</Badge>
                </div>
                <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--lilac)', marginBottom: 12 }}>{uc.count.toLocaleString()}</div>
                <div style={{ display: 'flex', height: 6, borderRadius: 3, overflow: 'hidden', gap: 1 }}>
                  {Object.entries(uc.actions).map(([action, count]) => (
                    <div key={action} style={{ width: `${(count/total)*100}%`, background: ACTION_COLORS[action], borderRadius: 3, transition: 'width 0.5s ease' }} title={`${action}: ${count}`} />
                  ))}
                </div>
                <div style={{ display: 'flex', gap: 12, marginTop: 10 }}>
                  {Object.entries(uc.actions).map(([action, count]) => (
                    <div key={action} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                      <div style={{ width: 6, height: 6, borderRadius: '50%', background: ACTION_COLORS[action] }} />
                      <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>{action}: {count}</span>
                    </div>
                  ))}
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Recent flags */}
      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '18px 24px', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)' }}>Recent Flags</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--danger)', animation: 'pulse 2s infinite' }} />
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Live</span>
          </div>
        </div>
        <div>
          {data.recent_flags.map((flag, i) => (
            <div key={flag.id} style={{
              padding: '14px 24px',
              borderBottom: i < data.recent_flags.length - 1 ? '1px solid rgba(168,0,232,0.08)' : 'none',
              display: 'grid', gridTemplateColumns: '120px 1fr 100px 80px',
              alignItems: 'center', gap: 16,
              transition: 'background 0.15s',
            }}
            onMouseEnter={e => e.currentTarget.style.background = 'rgba(168,0,232,0.05)'}
            onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
            >
              <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{formatRelativeTime(flag.timestamp)}</span>
              <span style={{ fontSize: 13, color: 'var(--text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{flag.prompt_preview}</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <div style={{ flex: 1, height: 4, borderRadius: 2, background: 'rgba(54,26,72,0.08)', overflow: 'hidden' }}>
                  <div style={{ width: `${flag.risk_score * 100}%`, height: '100%', background: flag.risk_score > 0.7 ? '#ef4444' : flag.risk_score > 0.4 ? '#f59e0b' : '#10b981', borderRadius: 2 }} />
                </div>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', width: 28, textAlign: 'right' }}>{(flag.risk_score * 100).toFixed(0)}%</span>
              </div>
              <div style={{ textAlign: 'right' }}><Badge type={flag.action.toLowerCase()}>{flag.action}</Badge></div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
