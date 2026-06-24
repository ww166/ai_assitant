/**
 * Beliefs 页面 — Bayesian Belief Store 视图。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';

export function BeliefsPage() {
  const [beliefs, setBeliefs] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ claim: '', confidence: 0.5, source_kind: 'user_stated' });

  const refresh = async () => {
    try {
      const [list, s] = await Promise.all([api.listBeliefs(100), api.beliefStats()]);
      setBeliefs(list.items || []);
      setStats(s);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream/belief', () => refresh());
    return unsub;
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.claim.trim()) return;
    setSubmitting(true);
    try {
      await api.addBelief(form);
      setForm({ claim: '', confidence: 0.5, source_kind: 'user_stated' });
      await refresh();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  const overrideConfidence = async (id: string, current: number) => {
    const newVal = prompt(`Override confidence (current: ${current.toFixed(3)}). Enter 0.001-0.999:`);
    if (!newVal) return;
    const conf = Number(newVal);
    if (isNaN(conf) || conf < 0.001 || conf > 0.999) {
      alert('Invalid confidence (must be 0.001-0.999)');
      return;
    }
    try {
      await api.overrideBelief(id, conf, 'manual override from web ui');
      await refresh();
    } catch (e: any) {
      alert(e.message);
    }
  };

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Beliefs (Bayesian)</h2>
      {error && <div className="error">{error}</div>}

      {stats && (
        <div className="grid grid-4">
          <div className="stat">
            <div className="stat-label">总数</div>
            <div className="stat-value">{stats.count}</div>
          </div>
          <div className="stat">
            <div className="stat-label">平均 confidence</div>
            <div className="stat-value">{(stats.avg_confidence * 100).toFixed(1)}%</div>
          </div>
          <div className="stat">
            <div className="stat-label">矛盾对</div>
            <div className="stat-value">{stats.contradictions}</div>
          </div>
          <div className="stat">
            <div className="stat-label">低 confidence</div>
            <div className="stat-value">{stats.low_confidence_count}</div>
          </div>
        </div>
      )}

      <div className="grid grid-2">
        <div>
          <h3>添加 Belief</h3>
          <form onSubmit={handleAdd} className="card">
            <div style={{ marginBottom: '8px' }}>
              <label>Claim</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={form.claim}
                onChange={e => setForm(f => ({ ...f, claim: e.target.value }))}
                placeholder="例:Python 性能优于 Ruby"
              />
            </div>
            <div style={{ marginBottom: '8px' }}>
              <label>Confidence: {form.confidence.toFixed(2)}</label>
              <input
                type="range" min="0.001" max="0.999" step="0.001"
                style={{ width: '100%' }}
                value={form.confidence}
                onChange={e => setForm(f => ({ ...f, confidence: Number(e.target.value) }))}
              />
            </div>
            <button type="submit" disabled={submitting}>
              {submitting ? '添加中...' : '添加 Belief'}
            </button>
          </form>
        </div>

        <div>
          <h3>Belief 列表 (按 confidence 排序)</h3>
          {beliefs.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>暂无 Belief</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Confidence</th>
                  <th>Source</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {beliefs.sort((a, b) => b.confidence - a.confidence).map(b => (
                  <tr key={b.id}>
                    <td>{(b.claim || '').slice(0, 50)}</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{
                          width: '60px', height: '8px',
                          background: 'var(--surface-2)', borderRadius: '4px', overflow: 'hidden',
                        }}>
                          <div style={{
                            width: `${b.confidence * 100}%`, height: '100%',
                            background: b.confidence < 0.5 ? 'var(--danger)' : b.confidence < 0.8 ? 'var(--warning)' : 'var(--success)',
                          }} />
                        </div>
                        <span style={{ fontFamily: 'monospace' }}>{b.confidence.toFixed(3)}</span>
                      </div>
                    </td>
                    <td><span className="badge">{b.source_kind}</span></td>
                    <td>
                      <button className="secondary" onClick={() => overrideConfidence(b.id, b.confidence)} style={{ fontSize: '11px', padding: '2px 8px' }}>Override</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
