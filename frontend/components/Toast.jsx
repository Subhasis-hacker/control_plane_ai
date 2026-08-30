import React, { createContext, useContext, useState, useCallback } from 'react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = 'info', duration = 4000) => {
    const id = Date.now();
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), duration);
  }, []);

  const borderColors = { success: '#10b981', error: '#ef4444', warning: '#f59e0b', info: '#A800E8' };

  return (
    <ToastContext.Provider value={showToast}>
      {children}
      <div style={{ position: 'fixed', top: 20, right: 20, zIndex: 10000, display: 'flex', flexDirection: 'column', gap: 10, pointerEvents: 'none' }}>
        {toasts.map(t => (
          <div key={t.id} style={{
            background: 'rgba(249,235,252,0.95)',
            backdropFilter: 'blur(20px)',
            border: `1px solid ${borderColors[t.type] || borderColors.info}40`,
            borderLeft: `3px solid ${borderColors[t.type] || borderColors.info}`,
            borderRadius: 10,
            padding: '12px 20px',
            fontSize: 13,
            fontWeight: 500,
            color: 'var(--text-primary)',
            boxShadow: '0 8px 32px rgba(54,26,72,0.12)',
            minWidth: 260,
            maxWidth: 360,
            pointerEvents: 'auto',
            animation: 'toast-in 0.3s ease-out',
          }}>
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
