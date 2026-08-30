import React, { useState, useEffect } from 'react';
import { Sidebar, TopBar } from './components/Layout';
import { ToastProvider } from './components/Toast';
import Overview from './views/Overview';
import LiveMonitor from './views/LiveMonitor';
import ReviewQueue from './views/ReviewQueue';
import PolicyEditor from './views/PolicyEditor';
import Analytics from './views/Analytics';
import Simulator from './views/Simulator';

const VIEWS = {
  'overview': Overview,
  'live-monitor': LiveMonitor,
  'review-queue': ReviewQueue,
  'policies': PolicyEditor,
  'analytics': Analytics,
  'simulator': Simulator,
};

export default function App() {
  const [activeView, setActiveView] = useState('overview');
  const [reviewCount, setReviewCount] = useState(8);
  const [viewKey, setViewKey] = useState(0);

  const navigate = (view) => {
    setActiveView(view);
    setViewKey(k => k + 1);
  };

  const ActiveView = VIEWS[activeView] || Overview;

  return (
    <ToastProvider>
      <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg)' }}>
        {/* Sidebar */}
        <Sidebar active={activeView} onNavigate={navigate} reviewCount={reviewCount} />

        {/* Main */}
        <div style={{ flex: 1, marginLeft: 240, display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <TopBar view={activeView} />
          <main style={{ flex: 1, padding: '28px 28px 60px', overflowY: 'auto' }}>
            {/* Subtle bg grid */}
            <div style={{
              position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 0,
              backgroundImage: `
                linear-gradient(rgba(168,0,232,0.04) 1px, transparent 1px),
                linear-gradient(90deg, rgba(168,0,232,0.04) 1px, transparent 1px)
              `,
              backgroundSize: '48px 48px',
            }} />
            {/* Glow orbs */}
            <div style={{ position: 'fixed', top: '10%', right: '20%', width: 400, height: 400, borderRadius: '50%', background: 'radial-gradient(circle, rgba(168,0,232,0.08) 0%, transparent 70%)', pointerEvents: 'none', zIndex: 0 }} />
            <div style={{ position: 'fixed', bottom: '20%', left: '30%', width: 300, height: 300, borderRadius: '50%', background: 'radial-gradient(circle, rgba(167,139,250,0.06) 0%, transparent 70%)', pointerEvents: 'none', zIndex: 0 }} />

            <div style={{ position: 'relative', zIndex: 1 }}>
              <ActiveView
                key={viewKey}
                onReviewCountChange={setReviewCount}
              />
            </div>
          </main>

          {/* Status bar */}
          <footer style={{
            position: 'fixed', bottom: 0, left: 240, right: 0,
            height: 32, background: 'rgba(255,251,253,0.95)',
            backdropFilter: 'blur(12px)',
            borderTop: '1px solid rgba(168,0,232,0.12)',
            display: 'flex', alignItems: 'center', gap: 10, padding: '0 24px',
            fontSize: 11, color: 'var(--text-muted)', zIndex: 50,
          }}>
            <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#10b981', boxShadow: '0 0 6px rgba(16,185,129,0.6)', animation: 'pulse 2s infinite' }} />
            <span>System Healthy</span>
            <span style={{ marginLeft: 'auto', opacity: 0.6 }}>
              ControlPlane.ai v1.0 · Updated {new Date().toLocaleTimeString()}
            </span>
          </footer>
        </div>
      </div>
    </ToastProvider>
  );
}
