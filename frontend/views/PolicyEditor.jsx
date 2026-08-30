import React, { useState, useEffect } from 'react';
import { API } from '../api';
import { Badge, Toggle, Slider, Button, Card } from '../components/UI';
import { useToast } from '../components/Toast';

const DETECTOR_COLORS = { pii: 'var(--accent-redact)', bias: '#f59e0b', hallucination: 'var(--accent-hallucination)', toxicity: '#ef4444', policy: '#10b981' };
const ACTIONS = ['ALLOW', 'REDACT', 'FLAG', 'BLOCK'];

function DetectorRow({ name, config, onChange }) {
  const color = DETECTOR_COLORS[name] || 'var(--accent-redact)';
  return (
    <div style={{
      padding: '18px 0', borderBottom: '1px solid rgba(168,0,232,0.1)',
      display: 'grid', gridTemplateColumns: '140px 1fr 200px 140px', gap: 20, alignItems: 'center',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <div style={{ width: 8, height: 8, borderRadius: '50%', background: color, boxShadow: `0 0 8px ${color}60` }} />
        <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', textTransform: 'capitalize' }}>{name}</span>
      </div>
      <div>
        <Slider
          value={config.threshold}
          min={0} max={1} step={0.05}
          label="Threshold"
          onChange={v => onChange({ ...config, threshold: v })}
        />
      </div>
      <div>
        <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 6 }}>Action on Trigger</div>
        <div style={{ display: 'flex', gap: 6 }}>
          {ACTIONS.map(a => (
            <button key={a} onClick={() => onChange({ ...config, action_on_trigger: a })} style={{
              padding: '4px 10px', borderRadius: 6, fontSize: 11, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter, sans-serif',
              background: config.action_on_trigger === a ? `rgba(${a === 'BLOCK' ? '239,68,68' : a === 'FLAG' ? '245,158,11' : a === 'REDACT' ? '129,140,248' : '16,185,129'},0.2)` : 'transparent',
              color: config.action_on_trigger === a ? (a === 'BLOCK' ? '#ef4444' : a === 'FLAG' ? '#f59e0b' : a === 'REDACT' ? 'var(--accent-redact)' : '#10b981') : 'var(--text-muted)',
              border: `1px solid ${config.action_on_trigger === a ? 'currentColor' : 'var(--border)'}`,
              transition: 'all 0.15s',
            }}>{a}</button>
          ))}
        </div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <Toggle checked={config.enabled} onChange={v => onChange({ ...config, enabled: v })} label={config.enabled ? 'Enabled' : 'Disabled'} />
      </div>
    </div>
  );
}

export default function PolicyEditor() {
  const [policies, setPolicies] = useState([]);
  const [selected, setSelected] = useState(null);
  const [config, setConfig] = useState(null);
  const [saving, setSaving] = useState(false);
  const showToast = useToast();

  useEffect(() => {
    API.getPolicies().then(r => {
      const list = (r.policies || []).map(p => ({
        ...p,
        is_active: p.enabled,
        applicable_geographies: (() => {
          try {
            const cfg = typeof p.config_json === 'string' ? JSON.parse(p.config_json) : (p.config_json || {});
            return cfg.blocked_topics ? ['global'] : ['global'];
          } catch { return ['global']; }
        })(),
        applicable_use_cases: p.use_case_name ? [p.use_case_name] : [],
        config_json: typeof p.config_json === 'string' ? JSON.parse(p.config_json) : (p.config_json || {}),
      }));
      setPolicies(list);
      if (list.length) selectPolicy(list[0]);
    }).catch(console.error);
  }, []);

  const selectPolicy = (p) => {
    setSelected(p);
    setConfig(typeof p.config_json === 'string' ? JSON.parse(p.config_json) : JSON.parse(JSON.stringify(p.config_json || {})));
  };

  const handleSave = async () => {
    setSaving(true);
    await API.updatePolicy(selected.id, config);
    setSaving(false);
    showToast(`Policy "${selected.name}" saved successfully`, 'success');
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 24, height: '100%' }} className="animate-fade-in">
      {/* Left: policy list */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {policies.map(p => (
          <Card key={p.id}
            onClick={() => selectPolicy(p)}
            glow={selected?.id === p.id}
            style={{
              padding: '16px 20px', cursor: 'pointer',
              background: selected?.id === p.id ? 'rgba(168,0,232,0.15)' : 'rgba(252,242,252,0.8)',
              transition: 'all 0.2s',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)' }}>{p.name}</div>
              <Badge type={p.is_active ? 'active' : 'inactive'} size="sm">{p.is_active ? 'Active' : 'Inactive'}</Badge>
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 10 }}>{p.description}</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {p.applicable_geographies.map(g => <span key={g} style={{ fontSize: 10, padding: '1px 6px', borderRadius: 4, background: 'rgba(168,0,232,0.12)', color: 'var(--primary-light)', border: '1px solid rgba(168,0,232,0.2)' }}>{g}</span>)}
            </div>
          </Card>
        ))}
      </div>

      {/* Right: editor */}
      {selected && config && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <Card>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
              <div>
                <div style={{ fontSize: 18, fontWeight: 800, color: 'var(--text-primary)' }}>{selected.name}</div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>v{selected.version} · {selected.applicable_use_cases.join(', ')}</div>
              </div>
              <Button onClick={handleSave} loading={saving}>Save Changes</Button>
            </div>
          </Card>

          <Card>
            <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 4 }}>Detector Configuration</div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 16 }}>Configure threshold and action for each safety detector</div>
            {Object.entries(config.detectors).map(([name, detectorConfig]) => (
              <DetectorRow
                key={name} name={name} config={detectorConfig}
                onChange={newCfg => setConfig(prev => ({ ...prev, detectors: { ...prev.detectors, [name]: newCfg } }))}
              />
            ))}
          </Card>

          <Card>
            <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 20 }}>Decision Rules</div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
              <Slider value={config.allow_below} min={0} max={1} step={0.05} label="Auto-ALLOW below risk score" onChange={v => setConfig(p => ({ ...p, allow_below: v }))} />
              <Slider value={config.block_above} min={0} max={1} step={0.05} label="Auto-BLOCK above risk score" onChange={v => setConfig(p => ({ ...p, block_above: v }))} />
            </div>
            <div style={{ marginTop: 20 }}>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8 }}>Aggregation Strategy</div>
              <div style={{ display: 'flex', gap: 8 }}>
                {['highest_severity', 'average', 'weighted'].map(agg => (
                  <button key={agg} onClick={() => setConfig(p => ({ ...p, aggregation: agg }))} style={{
                    padding: '8px 16px', borderRadius: 8, fontSize: 12, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter, sans-serif',
                    background: config.aggregation === agg ? 'var(--primary-subtle)' : 'transparent',
                    color: config.aggregation === agg ? 'var(--lilac)' : 'var(--text-muted)',
                    border: `1px solid ${config.aggregation === agg ? 'rgba(168,0,232,0.35)' : 'var(--border)'}`,
                    transition: 'all 0.15s',
                  }}>{agg.replace('_', ' ')}</button>
                ))}
              </div>
            </div>
            <div style={{ marginTop: 20 }}>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8 }}>Block Response Message</div>
              <input
                value={config.block_response}
                onChange={e => setConfig(p => ({ ...p, block_response: e.target.value }))}
                style={{
                  width: '100%', padding: '10px 14px', borderRadius: 8, fontSize: 13,
                  background: 'rgba(54,26,72,0.04)', border: '1px solid rgba(168,0,232,0.2)',
                  color: 'var(--text-primary)', outline: 'none', fontFamily: 'Inter, sans-serif',
                }}
              />
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
