/**
 * Hooks 页面 — 38 Hook 事件 + 订阅管理。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';
import { HOOK_EVENTS, HOOK_TYPE_IDS } from '../lib/terminology';

export function HooksPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [subs, setSubs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(true);
  const [form, setForm] = useState({
    event: 'PreToolUse',
    matcher: '*',
    type: 'command',
    command: 'echo test',
  });

  const refresh = async () => {
    try {
      const [e, s] = await Promise.all([api.listHookEvents(), api.listSubscriptions()]);
      setEvents(e.items || []);
      setSubs(s || []);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream/hook', () => refresh());
    return unsub;
  }, []);

  const handleSubscribe = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.subscribeHook({
        event: form.event,
        matcher: form.matcher,
        type: form.type,
        command: form.type === 'command' ? form.command : undefined,
      });
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleUnsubscribe = async (id: string) => {
    try {
      await api.unsubscribeHook(id);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleFire = async (event: string) => {
    try {
      const result = await api.fireHook(event);
      alert(`Fired ${result.fired} hook(s) for ${event}`);
      await refresh();
    } catch (e: any) {
      alert(e.message);
    }
  };

  if (loading) return <div className="spinner" />;

  // Group events by category
  const grouped = events.reduce((acc: any, e: any) => {
    (acc[e.category] = acc[e.category] || []).push(e);
    return acc;
  }, {});

  return (
    <div className="page">
      <h2>Hooks (38 事件 / 6 executor)</h2>
      {error && <div className="error">{error}</div>}

      <div className="grid grid-2">
        <div>
          <h3>活跃订阅 ({subs.length})</h3>
          {subs.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>暂无订阅</p>
          ) : (
            <table>
              <thead><tr><th>ID</th><th>Event</th><th>Type</th><th>Fired</th><th>操作</th></tr></thead>
              <tbody>
                {subs.map(s => (
                  <tr key={s.id}>
                    <td><code style={{ fontSize: '11px' }}>{s.id.slice(0, 14)}</code></td>
                    <td>{s.event}</td>
                    <td><span className="badge">{s.type}</span></td>
                    <td>{s.fire_count}</td>
                    <td>
                      <button className="danger" onClick={() => handleUnsubscribe(s.id)} style={{ fontSize: '11px', padding: '2px 8px' }}>×</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          <h3 style={{ marginTop: '20px' }}>添加订阅</h3>
          <form onSubmit={handleSubscribe} className="card">
            <div style={{ marginBottom: '8px' }}>
              <label>Event</label>
              <select
                style={{ width: '100%', marginTop: '4px' }}
                value={form.event}
                onChange={e => setForm(f => ({ ...f, event: e.target.value }))}
              >
                {events.map(e => <option key={e.id} value={e.id}>{e.id}</option>)}
              </select>
            </div>
            <div style={{ marginBottom: '8px' }}>
              <label>Matcher (工具名/路径,"*" 匹配全部)</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={form.matcher}
                onChange={e => setForm(f => ({ ...f, matcher: e.target.value }))}
              />
            </div>
            <div style={{ marginBottom: '8px' }}>
              <label>Type</label>
              <select
                style={{ width: '100%', marginTop: '4px' }}
                value={form.type}
                onChange={e => setForm(f => ({ ...f, type: e.target.value }))}
              >
                {HOOK_TYPE_IDS.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            {form.type === 'command' && (
              <div style={{ marginBottom: '8px' }}>
                <label>Command</label>
                <input
                  style={{ width: '100%', marginTop: '4px' }}
                  value={form.command}
                  onChange={e => setForm(f => ({ ...f, command: e.target.value }))}
                />
              </div>
            )}
            <button type="submit">订阅</button>
          </form>
        </div>

        <div>
          <h3>事件目录 (38 个,按 category 分组)</h3>
          <button onClick={() => setShowAll(!showAll)} className="secondary" style={{ marginBottom: '8px' }}>
            {showAll ? '折叠' : '展开'}
          </button>
          {Object.entries(grouped).map(([cat, evts]: [string, any]) => (
            <div key={cat} className="card" style={{ marginBottom: '8px' }}>
              <strong>{cat}</strong> ({evts.length})
              {showAll && (
                <ul style={{ marginTop: '8px', paddingLeft: '20px', fontSize: '12px' }}>
                  {evts.map((e: any) => (
                    <li key={e.id}>
                      <code>{e.id}</code>{' '}
                      <button
                        onClick={() => handleFire(e.id)}
                        style={{ fontSize: '10px', padding: '0 6px', marginLeft: '8px' }}
                      >fire</button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
