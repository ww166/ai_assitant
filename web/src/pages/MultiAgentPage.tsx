/**
 * Multi-Agent 页面 — 7 协议 / 能力状态总览。
 */
import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import { MULTIAGENT_PROTOCOLS } from '../lib/terminology';

export function MultiAgentPage() {
  const [protocols, setProtocols] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const p = await api.listProtocols();
        setProtocols(p.items || []);
        setError(null);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Multi-Agent Protocols</h2>
      {error && <div className="error">{error}</div>}

      <p style={{ color: 'var(--text-dim)', marginBottom: '16px' }}>
        v7 支持 6 个多 Agent 协议 + 1 个 deadlock 检测能力,跟 v7-services.multiagent 真实 API 对应。
      </p>

      <div className="grid grid-3">
        {MULTIAGENT_PROTOCOLS.map(p => {
          const status = protocols.find(x => x.id === p.id);
          const impl = status?.implemented ?? false;
          return (
            <div key={p.id} className="card">
              <div className="card-row">
                <strong>{p.name}</strong>
                {impl
                  ? <span className="badge success">✓ 实现</span>
                  : <span className="badge">计划中</span>}
              </div>
              <code style={{ fontSize: '11px', color: 'var(--text-dim)' }}>{p.id}</code>
            </div>
          );
        })}
      </div>
    </div>
  );
}
