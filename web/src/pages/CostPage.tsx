/**
 * Cost / SLO 页面 — 实时成本 + SLO 摘要。
 */
import { useEffect, useState } from 'react';
import { api } from '../lib/api';

export function CostPage() {
  const [cost, setCost] = useState<any>(null);
  const [slo, setSlo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [recording, setRecording] = useState(false);

  const refresh = async () => {
    try {
      const [c, s] = await Promise.all([api.getCost(), api.getSlo()]);
      setCost(c);
      setSlo(s);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 10000);
    return () => clearInterval(id);
  }, []);

  const recordCost = async (model: string, usd: number) => {
    setRecording(true);
    try {
      await api.recordCost(model, usd);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRecording(false);
    }
  };

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Cost / SLO</h2>
      {error && <div className="error">{error}</div>}

      {cost && (
        <>
          <h3>实时成本</h3>
          <div className="grid grid-4">
            <div className="stat">
              <div className="stat-label">今日 (USD)</div>
              <div className="stat-value">${cost.today_usd.toFixed(2)}</div>
            </div>
            <div className="stat">
              <div className="stat-label">预算</div>
              <div className="stat-value">${cost.budget_usd}</div>
            </div>
            <div className="stat">
              <div className="stat-label">消耗百分比</div>
              <div className="stat-value">{cost.consumed_percent.toFixed(1)}%</div>
            </div>
            <div className="stat">
              <div className="stat-label">剩余</div>
              <div className="stat-value">${(cost.budget_usd - cost.today_usd).toFixed(2)}</div>
            </div>
          </div>

          {Object.keys(cost.by_model).length > 0 && (
            <>
              <h3>按 Model 拆分</h3>
              <table>
                <thead><tr><th>Model</th><th>Cost (USD)</th></tr></thead>
                <tbody>
                  {Object.entries(cost.by_model).map(([m, u]) => (
                    <tr key={m}><td>{m}</td><td>${(u as number).toFixed(2)}</td></tr>
                  ))}
                </tbody>
              </table>
            </>
          )}

          <h3>记录 LLM 成本</h3>
          <div className="card">
            <div style={{ display: 'flex', gap: '8px' }}>
              <input id="cmodel" placeholder="model" defaultValue="claude-fable-5" />
              <input id="cusd" type="number" step="0.01" defaultValue="0.05" />
              <button
                onClick={() => {
                  const m = (document.getElementById('cmodel') as HTMLInputElement).value;
                  const u = Number((document.getElementById('cusd') as HTMLInputElement).value);
                  recordCost(m, u);
                }}
                disabled={recording}
              >记录</button>
            </div>
          </div>
        </>
      )}

      {slo && (
        <>
          <h3>SLO 摘要</h3>
          <div className="grid grid-4">
            <div className="stat">
              <div className="stat-label">Availability (30d)</div>
              <div className="stat-value">{(slo.availability_30d_ratio * 100).toFixed(4)}%</div>
            </div>
            <div className="stat">
              <div className="stat-label">Error Budget 消耗</div>
              <div className="stat-value">{slo.error_budget_consumed_percent.toFixed(1)}%</div>
            </div>
            <div className="stat">
              <div className="stat-label">Burn Rate 1h</div>
              <div className="stat-value">{slo.burn_rate_1h.toFixed(2)}x</div>
            </div>
            <div className="stat">
              <div className="stat-label">Cache Hit Rate</div>
              <div className="stat-value">{(slo.cache_hit_rate * 100).toFixed(1)}%</div>
            </div>
            <div className="stat">
              <div className="stat-label">P99 Latency</div>
              <div className="stat-value">{slo.p99_latency_seconds.toFixed(2)}s</div>
            </div>
            <div className="stat">
              <div className="stat-label">Deadlock-free (1h)</div>
              <div className="stat-value">{slo.deadlock_free_1h ? '✓' : '✗'}</div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
