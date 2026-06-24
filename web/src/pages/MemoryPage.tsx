/**
 * Memory 页面 — 6 层记忆切换 + items 列表。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';
import { MEMORY_LAYERS } from '../lib/terminology';

export function MemoryPage() {
  const [activeLayer, setActiveLayer] = useState<string>('L0');
  const [items, setItems] = useState<any[]>([]);
  const [layerInfo, setLayerInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [content, setContent] = useState('');
  const [importance, setImportance] = useState(0.5);

  const refresh = async () => {
    setLoading(true);
    try {
      const [layers, list] = await Promise.all([
        api.getMemoryLayers(),
        api.listMemory(activeLayer, ''),
      ]);
      setLayerInfo(layers);
      setItems(list.items || []);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { refresh(); }, [activeLayer]);
  useEffect(() => {
    const unsub = subscribeSSE('/events/stream', (type) => {
      if (type.startsWith('memory.')) refresh();
    });
    return unsub;
  }, [activeLayer]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) return;
    try {
      await api.addMemory(activeLayer, content, importance);
      setContent('');
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="page">
      <h2>Memory (L0~L5)</h2>
      {error && <div className="error">{error}</div>}

      <div className="card" style={{ marginBottom: '16px' }}>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {MEMORY_LAYERS.map(l => (
            <button
              key={l.id}
              className={activeLayer === l.id ? '' : 'secondary'}
              onClick={() => setActiveLayer(l.id)}
            >
              {l.id} — {l.name} (TTL: {l.defaultTtlHours}h)
              {layerInfo?.[l.id] && (
                <span style={{ marginLeft: '8px', color: 'var(--text-dim)' }}>
                  {layerInfo[l.id].item_count} items
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-2">
        <div>
          <h3>添加 Item</h3>
          <form onSubmit={handleAdd} className="card">
            <div style={{ marginBottom: '8px' }}>
              <label>内容</label>
              <textarea
                style={{ width: '100%', marginTop: '4px', minHeight: '80px' }}
                value={content}
                onChange={e => setContent(e.target.value)}
                placeholder="例:用户偏好 Python over Ruby"
              />
            </div>
            <div style={{ marginBottom: '8px' }}>
              <label>Importance: {importance.toFixed(2)}</label>
              <input
                type="range" min="0" max="1" step="0.05"
                style={{ width: '100%' }}
                value={importance}
                onChange={e => setImportance(Number(e.target.value))}
              />
            </div>
            <button type="submit">添加到 {activeLayer}</button>
          </form>
        </div>

        <div>
          <h3>{activeLayer} Items ({items.length})</h3>
          {loading ? <div className="spinner" /> : items.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>该层暂无 items</p>
          ) : (
            <table>
              <thead><tr><th>ID</th><th>Content</th><th>Importance</th><th>Tags</th></tr></thead>
              <tbody>
                {items.map(it => (
                  <tr key={it.id}>
                    <td><code style={{ fontSize: '11px' }}>{it.id.slice(0, 14)}</code></td>
                    <td>{(it.content || '').slice(0, 60)}</td>
                    <td>{(it.importance * 100).toFixed(0)}%</td>
                    <td>
                      {(it.tags || []).map((t: string) => <span key={t} className="badge" style={{ marginRight: '4px' }}>{t}</span>)}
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
