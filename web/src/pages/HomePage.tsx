/**
 * v7 7 大核心域的 React 视图 — 主页(目标:统一术语表 + 实时 SLO)。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';
import { CORE_DOMAINS } from '../lib/terminology';

export function HomePage() {
  const [terminology, setTerminology] = useState<any>(null);
  const [slo, setSlo] = useState<any>(null);
  const [cost, setCost] = useState<any>(null);
  const [events, setEvents] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = async () => {
    try {
      const [term, s, c] = await Promise.all([
        api.getTerminology(),
        api.getSlo(),
        api.getCost(),
      ]);
      setTerminology(term);
      setSlo(s);
      setCost(c);
      setError(null);
    } catch (e: any) {
      setError(e.message || 'load failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream', (type) => {
      setEvents(prev => [`${new Date().toISOString().slice(11, 19)} ${type}`, ...prev].slice(0, 20));
    });
    const interval = setInterval(refresh, 30000);
    return () => { unsub(); clearInterval(interval); };
  }, []);

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>v7 System Overview</h2>
      {error && <div className="error">{error}</div>}

      <h3>SLO / 实时指标</h3>
      {slo && (
        <div className="grid grid-4">
          <div className="stat">
            <div className="stat-label">Availability (30d)</div>
            <div className="stat-value">{(slo.availability_30d_ratio * 100).toFixed(4)}%</div>
            <div className="stat-sub">SLO: 99.9%</div>
          </div>
          <div className="stat">
            <div className="stat-label">Error Budget</div>
            <div className="stat-value">{slo.error_budget_consumed_percent.toFixed(1)}%</div>
            <div className="stat-sub">consumed</div>
          </div>
          <div className="stat">
            <div className="stat-label">Burn Rate (1h)</div>
            <div className="stat-value">{slo.burn_rate_1h.toFixed(2)}x</div>
            <div className="stat-sub">SLO 1x baseline</div>
          </div>
          <div className="stat">
            <div className="stat-label">Cost Today</div>
            <div className="stat-value">${cost?.today_usd.toFixed(2) || '0.00'}</div>
            <div className="stat-sub">budget: ${cost?.budget_usd || 50}</div>
          </div>
        </div>
      )}

      <h3>七大核心域</h3>
      <p style={{ color: 'var(--text-dim)', marginBottom: '12px' }}>
        v7 系统按 7 个域组织,每个域对应一个 router,一个页面,一个 TUI pane。
      </p>
      <div className="grid grid-4">
        {CORE_DOMAINS.map(d => (
          <a key={d.id} href={`#/${d.id === 'goal' ? 'goals' : d.id === 'multiagent' ? 'multiagent' : d.id === 'orchestration' ? 'cost' : `${d.id}s`}`} className="stat" style={{ textDecoration: 'none' }}>
            <div style={{ fontSize: '24px' }}>{d.icon}</div>
            <div className="stat-value" style={{ fontSize: '18px' }}>{d.name}</div>
            <div className="stat-sub">{d.route}</div>
          </a>
        ))}
      </div>

      {terminology && (
        <>
          <h3>统一术语表(单一真相源)</h3>
          <div className="grid grid-2">
            <div className="card">
              <strong>12 条不变量 (I-1 ~ I-12)</strong>
              <ul style={{ marginTop: '8px', paddingLeft: '20px' }}>
                {terminology.invariants.map((i: any) => (
                  <li key={i.id}><code>{i.id}</code> — {i.name}</li>
                ))}
              </ul>
            </div>
            <div className="card">
              <strong>38 Hook 事件 (按 category 分组)</strong>
              <ul style={{ marginTop: '8px', paddingLeft: '20px', fontSize: '12px' }}>
                {Object.entries(
                  terminology.hook_events.reduce((acc: any, e: any) => {
                    (acc[e.category] = acc[e.category] || []).push(e);
                    return acc;
                  }, {})
                ).map(([cat, events]: [string, any]) => (
                  <li key={cat}><strong>{cat}:</strong> {events.length}</li>
                ))}
              </ul>
            </div>
            <div className="card">
              <strong>6 层记忆</strong>
              <ul style={{ marginTop: '8px', paddingLeft: '20px' }}>
                {terminology.memory_layers.map((l: any) => (
                  <li key={l.id}><code>{l.id}</code> — {l.name} (TTL: {l.default_ttl_hours}h)</li>
                ))}
              </ul>
            </div>
            <div className="card">
              <strong>5 种约束边关系</strong>
              <ul style={{ marginTop: '8px', paddingLeft: '20px' }}>
                {terminology.constraint_edges.map((e: any) => (
                  <li key={e.id}>
                    <span style={{ display: 'inline-block', width: '12px', height: '12px', background: e.color, borderRadius: '2px', marginRight: '6px' }} />
                    <code>{e.id}</code> — {e.name}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}

      {events.length > 0 && (
        <>
          <h3>实时事件流 (SSE)</h3>
          <div className="card" style={{ maxHeight: '200px', overflow: 'auto', fontFamily: 'monospace', fontSize: '12px' }}>
            {events.map((e, i) => <div key={i}>{e}</div>)}
          </div>
        </>
      )}
    </div>
  );
}
