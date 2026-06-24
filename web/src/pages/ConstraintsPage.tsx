/**
 * Constraints 页面 — 约束图视图(节点 + 5 种边)。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';
import { CONSTRAINT_EDGES } from '../lib/terminology';

export function ConstraintsPage() {
  const [graph, setGraph] = useState<{ nodes: any[]; edges: any[] }>({ nodes: [], edges: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [predicate, setPredicate] = useState('');
  const [scope, setScope] = useState('session');

  const refresh = async () => {
    try {
      const g = await api.getConstraintGraph();
      setGraph(g);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream/constraint', () => refresh());
    return unsub;
  }, []);

  const addConstraint = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!predicate.trim()) return;
    try {
      await api.addConstraint({ predicate, scope });
      setPredicate('');
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Constraints (I-12 Propagation)</h2>
      {error && <div className="error">{error}</div>}

      <div className="grid grid-2">
        <div>
          <h3>添加约束节点</h3>
          <form onSubmit={addConstraint} className="card">
            <div style={{ marginBottom: '8px' }}>
              <label>Predicate (描述)</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={predicate}
                onChange={e => setPredicate(e.target.value)}
                placeholder="例:all_requests_must_be_safe"
              />
            </div>
            <div style={{ marginBottom: '8px' }}>
              <label>Scope</label>
              <select
                style={{ width: '100%', marginTop: '4px' }}
                value={scope}
                onChange={e => setScope(e.target.value)}
              >
                <option value="global">global</option>
                <option value="project">project</option>
                <option value="session">session</option>
                <option value="goal">goal</option>
                <option value="operation">operation</option>
                <option value="turn">turn</option>
              </select>
            </div>
            <button type="submit">添加</button>
          </form>

          <h3>图例:5 种边</h3>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {CONSTRAINT_EDGES.map(e => (
              <li key={e.id} style={{ padding: '4px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{
                  display: 'inline-block', width: '30px', height: '4px', background: e.color, borderRadius: '2px',
                }} />
                <code>{e.id}</code> — {e.name}
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h3>约束图 ({graph.nodes.length} 节点, {graph.edges.length} 边)</h3>
          {graph.nodes.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>暂无约束</p>
          ) : (
            <>
              <h4 style={{ marginTop: '12px' }}>节点</h4>
              <table>
                <thead><tr><th>ID</th><th>Predicate</th><th>Scope</th><th>State</th></tr></thead>
                <tbody>
                  {graph.nodes.map((n: any) => (
                    <tr key={n.id}>
                      <td><code style={{ fontSize: '11px' }}>{n.id.slice(0, 18)}</code></td>
                      <td>{n.predicate}</td>
                      <td><span className="badge">{n.scope}</span></td>
                      <td><span className="badge success">{n.state}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {graph.edges.length > 0 && (
                <>
                  <h4 style={{ marginTop: '16px' }}>边 (I-12 传播路径)</h4>
                  <table>
                    <thead><tr><th>Source</th><th>Relation</th><th>Target</th></tr></thead>
                    <tbody>
                      {graph.edges.map((e: any, i: number) => {
                        const rel = CONSTRAINT_EDGES.find(r => r.id === e.relation);
                        return (
                          <tr key={i}>
                            <td><code style={{ fontSize: '11px' }}>{e.source.slice(0, 14)}</code></td>
                            <td>
                              <span style={{
                                display: 'inline-block', padding: '2px 8px', borderRadius: '4px',
                                background: rel?.color + '33', color: rel?.color,
                              }}>{e.relation}</span>
                            </td>
                            <td><code style={{ fontSize: '11px' }}>{e.target.slice(0, 14)}</code></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
