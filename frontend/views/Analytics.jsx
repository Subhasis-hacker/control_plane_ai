import React, { useState, useEffect } from 'react';
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine, Cell
} from 'recharts';
import { API } from '../api';
import { Card, StatCard } from '../components/UI';

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: 'rgba(252,242,252,0.97)', border: '1px solid rgba(168,0,232,0.3)', borderRadius: 10, padding: '12px 16px', minWidth: 140 }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ display: 'flex', justifyContent: 'space-between', gap: 16, fontSize: 12, color: p.color || 'var(--text-secondary)', fontWeight: 500, marginBottom: 2 }}>
          <span>{p.name}</span>
          <span style={{ fontWeight: 700 }}>{typeof p.value === 'number' ? p.value.toFixed(p.value < 1 ? 2 : 0) : p.value}</span>
        </div>
      ))}
    </div>
  );
};

const PERIODS = ['24h', '7d', '30d'];

export default function Analytics() {
  const [period, setPeriod] = useState('24h');
  const [metrics, setMetrics] = useState(null);
  const [detectors, setDetectors] = useState(null);
  const [timeSeries, setTimeSeries] = useState([]);

  useEffect(() => {
    setMetrics(null);
    setDetectors(null);
    Promise.all([
      API.getMetrics(period),
      API.getDetectorBreakdown(period),
      API.getTimeSeries(period, period === '24h' ? '1h' : period === '7d' ? '6h' : '1d'),
    ]).then(([m, d, ts]) => {
      setMetrics(m.metrics);
      setDetectors(d.detectors);
      setTimeSeries(ts.data.map(r => ({ ...r, label: new Date(r.timestamp).getHours() + ':00' })));
    }).catch(console.error);
  }, [period]);

  const detectorChartData = detectors ? Object.entries(detectors).map(([name, d]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    'Trigger Rate': d.trigger_rate,
    'Avg Score': +(d.avg_score * 100).toFixed(1),
  })) : [];

  const detectorColors = ['var(--accent-redact)', '#f59e0b', 'var(--accent-hallucination)', '#ef4444', '#10b981'];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }} className="animate-fade-in">
      {/* Period selector */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>All metrics for the selected period</div>
        <div style={{ display: 'flex', gap: 4, background: 'rgba(252,242,252,0.8)', padding: 4, borderRadius: 10, border: '1px solid var(--border)' }}>
          {PERIODS.map(p => (
            <button key={p} onClick={() => setPeriod(p)} style={{
              padding: '7px 18px', borderRadius: 8, fontSize: 12, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter, sans-serif',
              background: period === p ? 'var(--primary)' : 'transparent',
              color: period === p ? '#fff' : 'var(--text-muted)',
              border: 'none', transition: 'all 0.15s',
              boxShadow: period === p ? '0 0 12px rgba(168,0,232,0.4)' : 'none',
            }}>{p}</button>
          ))}
        </div>
      </div>

      {/* Metric cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 16 }}>
        {metrics ? (
          <>
            <StatCard title="Total Interactions" value={metrics.total_interactions.toLocaleString()} color="rgba(168,0,232,0.1)" />
            <StatCard title="Precision" value={`${metrics.precision}%`} color="rgba(16,185,129,0.1)" />
            <StatCard title="Recall" value={`${metrics.recall}%`} color="rgba(129,140,248,0.1)" />
            <StatCard title="False Positive Rate" value={`${metrics.false_positive_rate}%`} color="rgba(245,158,11,0.1)" />
          </>
        ) : [...Array(4)].map((_, i) => (
          <div key={i} style={{ height: 110, borderRadius: 14, background: 'rgba(168,0,232,0.08)', animation: 'shimmer 1.5s infinite', backgroundSize: '200% 100%' }} />
        ))}
      </div>

      {/* Charts */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
        {/* Interactions over time */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Interactions Over Time</div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={timeSeries} margin={{ left: -10, right: 10 }}>
              <defs>
                <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#A800E8" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#A800E8" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="flagGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="total" stroke="#A800E8" fill="url(#totalGrad)" strokeWidth={2} name="Total" />
              <Area type="monotone" dataKey="flagged" stroke="#f59e0b" fill="url(#flagGrad)" strokeWidth={2} strokeDasharray="4 2" name="Flagged" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        {/* Stacked action distribution */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Action Distribution Over Time</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={timeSeries} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="allowed" stackId="a" fill="#10b981" name="ALLOW" />
              <Bar dataKey="redacted" stackId="a" fill="var(--accent-redact)" name="REDACT" />
              <Bar dataKey="flagged" stackId="a" fill="#f59e0b" name="FLAG" />
              <Bar dataKey="blocked" stackId="a" fill="#ef4444" name="BLOCK" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Detector performance */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Detector Performance</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={detectorChartData} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="Trigger Rate" radius={[4,4,0,0]}>
                {detectorChartData.map((_, i) => <Cell key={i} fill={detectorColors[i]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Risk score distribution */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Risk Score Distribution</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={[...Array(10)].map((_, i) => ({
              range: `${i*10}-${(i+1)*10}`,
              count: Math.floor(Math.random() * (i < 2 ? 300 : i < 5 ? 150 : 60) + 10),
            }))} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="range" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" radius={[4,4,0,0]} name="Count">
                {[...Array(10)].map((_, i) => (
                  <Cell key={i} fill={i < 3 ? '#10b981' : i < 6 ? '#f59e0b' : i < 8 ? 'var(--accent-risk-orange)' : '#ef4444'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Latency */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Latency Trend (ms)</div>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={timeSeries.slice(0, 24).map(d => ({ ...d, p50: d.avg_latency_ms * 0.8, p95: d.avg_latency_ms * 1.4, p99: d.avg_latency_ms * 2.1 }))} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Line type="monotone" dataKey="p50" stroke="#10b981" strokeWidth={2} dot={false} name="P50" />
              <Line type="monotone" dataKey="p95" stroke="#f59e0b" strokeWidth={2} dot={false} name="P95" />
              <Line type="monotone" dataKey="p99" stroke="#ef4444" strokeWidth={2} dot={false} name="P99" />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {/* False positive trend */}
        <Card>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>False Positive Rate Trend</div>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={timeSeries.slice(0, 24).map(d => ({ ...d, fp_rate: 10 + Math.random() * 15 }))} margin={{ left: -10, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 10 }} domain={[0, 40]} />
              <Tooltip content={<CustomTooltip />} />
              <ReferenceLine y={20} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: 'Target 20%', fill: '#f59e0b', fontSize: 10 }} />
              <Line type="monotone" dataKey="fp_rate" stroke="var(--accent-redact)" strokeWidth={2} dot={false} name="FP Rate %" fill="var(--accent-redact)" />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
