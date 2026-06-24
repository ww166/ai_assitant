/**
 * Audit / Safety / Admin 页面 — audit log + safety check + 健康快照。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';

export function AuditPage() {
  const [audit, setAudit] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [content, setContent] = useState('');
  const [safetyResult, setSafetyResult] = useState<any>(null);

  const refresh = async () => {
    try {
      const [a, h] = await Promise.all([api.getAudit(50), api.getHealthSnapshot()]);
      setAudit(a || []);
      setHealth(h);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream', (type) => {
      if (type === 'audit.event' || type.startsWith('goal.') || type.startsWith('hook.') || type.startsWith('belief.')) {
        refresh();
      }
    });
    return unsub;
  }, []);

  const checkSafety = async () => {
    if (!content.trim()) return;
    try {
      const result = await api.safetyCheck(content);
      setSafetyResult(result);
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Audit / Safety / Admin</h2>
      {error && <div className="error">{error}</div>}

      {health && (
        <>
          <h3>健康快照</h3>
          <div className="grid grid-4">
            <div className="stat">
              <div className="stat-label">Goals</div>
              <div className="stat-value">{health.goals_count}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Beliefs</div>
              <div className="stat-value">{health.beliefs_count}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Active Sessions</div>
              <div className="stat-value">{health.active_sessions}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Cost Today</div>
              <div className="stat-value">${health.cost_today_usd?.toFixed(2) || '0.00'}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Events Published</div>
              <div className="stat-value">{health.events_published}</div>
            </div>
            <div className="stat">
              <div className="stat-label">Audit Count</div>
              <div className="stat-value">{health.audit_count}</div>
            </div>
          </div>

          {health.memory_items && (
            <>
              <h3>Memory Layers</h3>
              <div className="grid grid-3">
                {Object.entries(health.memory_items).map(([k, v]: [string, any]) => (
                  <div key={k} className="stat">
                    <div className="stat-label">{k}</div>
                    <div className="stat-value">{v as number}</div>
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}

      <div className="grid grid-2">
        <div>
          <h3>Safety Check (PII / Injection)</h3>
          <textarea
            value={content}
            onChange={e => setContent(e.target.value)}
            placeholder="粘贴内容,检测 PII / Prompt Injection"
            style={{ width: '100%', minHeight: '100px' }}
          />
          <button onClick={checkSafety} style={{ marginTop: '8px' }}>检查</button>
          {safetyResult && (
            <div className="card" style={{ marginTop: '12px' }}>
              <div>
                决策:{' '}
                <span className={`badge ${safetyResult.decision === 'allow' ? 'success' : safetyResult.decision === 'redact' ? 'warning' : 'danger'}`}>
                  {safetyResult.decision}
                </span>
              </div>
              {safetyResult.pii_detected && (
                <div style={{ marginTop: '8px' }}>
                  PII 命中: {safetyResult.pii_patterns.join(', ')}
                </div>
              )}
              {safetyResult.injection_detected && (
                <div style={{ marginTop: '8px', color: 'var(--danger)' }}>
                  ⚠ Prompt Injection 命中
                </div>
              )}
            </div>
          )}
        </div>

        <div>
          <h3>Audit Log ({audit.length})</h3>
          {audit.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>暂无 audit 记录</p>
          ) : (
            <div style={{ maxHeight: '400px', overflow: 'auto', fontSize: '12px', fontFamily: 'monospace' }}>
              {audit.map((e, i) => (
                <div key={i} style={{ padding: '4px 0', borderBottom: '1px solid var(--border)' }}>
                  <span style={{ color: 'var(--text-dim)' }}>{e.timestamp?.slice(11, 19)}</span>{' '}
                  <span style={{ color: 'var(--accent)' }}>{e.action}</span>{' '}
                  {Object.entries(e).filter(([k]) => !['timestamp', 'action'].includes(k)).slice(0, 2).map(([k, v]) => (
                    <span key={k} style={{ color: 'var(--text-dim)' }}>{k}={String(v).slice(0, 20)} </span>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
