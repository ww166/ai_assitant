/**
 * Goals 页面 — 提交 / 列表 / 详情 / 阶段推进 / 暂停续跑取消。
 */
import { useEffect, useState } from 'react';
import { api, subscribeSSE } from '../lib/api';
import { GOAL_STATUSES, KERNEL_PHASES } from '../lib/terminology';

export function GoalsPage() {
  const [goals, setGoals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ description: '', cost_budget_usd: 10, priority: 0.5 });

  const refresh = async () => {
    try {
      const result = await api.listGoals({ limit: 50 });
      setGoals(result.items || []);
      setError(null);
    } catch (e: any) {
      setError(e.message || 'load failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
    const unsub = subscribeSSE('/events/stream/goals', (type, payload) => {
      // 任何 goal.* 事件都触发刷新
      if (type.startsWith('goal.')) refresh();
    });
    return unsub;
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.description.trim()) return;
    setSubmitting(true);
    try {
      const goal = await api.submitGoal({
        description: form.description,
        cost_budget_usd: form.cost_budget_usd,
        priority: form.priority,
      });
      setForm({ description: '', cost_budget_usd: 10, priority: 0.5 });
      setSelected(goal.id);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  const selected_goal = goals.find(g => g.id === selected);

  if (loading) return <div className="spinner" />;

  return (
    <div className="page">
      <h2>Goals</h2>
      {error && <div className="error">{error}</div>}

      <div className="grid grid-2">
        <div>
          <h3>提交新 Goal</h3>
          <form onSubmit={handleSubmit} className="card">
            <div style={{ marginBottom: '12px' }}>
              <label>描述</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={form.description}
                onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                placeholder="例:写一个 README"
              />
            </div>
            <div style={{ marginBottom: '12px' }}>
              <label>成本预算 (USD)</label>
              <input
                type="number" step="0.1" min="0" max="1000"
                style={{ width: '100%', marginTop: '4px' }}
                value={form.cost_budget_usd}
                onChange={e => setForm(f => ({ ...f, cost_budget_usd: Number(e.target.value) }))}
              />
            </div>
            <div style={{ marginBottom: '12px' }}>
              <label>优先级 (0-1)</label>
              <input
                type="number" step="0.1" min="0" max="1"
                style={{ width: '100%', marginTop: '4px' }}
                value={form.priority}
                onChange={e => setForm(f => ({ ...f, priority: Number(e.target.value) }))}
              />
            </div>
            <button type="submit" disabled={submitting}>
              {submitting ? '提交中...' : '提交 Goal'}
            </button>
          </form>

          <h3>列表 ({goals.length})</h3>
          {goals.length === 0 ? (
            <p style={{ color: 'var(--text-dim)' }}>暂无 Goal</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>描述</th>
                  <th>状态</th>
                  <th>阶段</th>
                  <th>预算</th>
                </tr>
              </thead>
              <tbody>
                {goals.map(g => (
                  <tr
                    key={g.id}
                    onClick={() => setSelected(g.id)}
                    style={{ cursor: 'pointer', background: g.id === selected ? 'var(--surface-2)' : undefined }}
                  >
                    <td><code style={{ fontSize: '11px' }}>{g.id.slice(0, 16)}</code></td>
                    <td>{(g.description || '').slice(0, 50)}</td>
                    <td>
                      <span className={`badge ${g.status === 'achieved' ? 'success' : g.status === 'failed' || g.status === 'abandoned' ? 'danger' : 'warning'}`}>
                        {g.status}
                      </span>
                    </td>
                    <td>{g.current_phase || '-'}</td>
                    <td>${g.cost_budget_usd || 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div>
          {selected_goal ? (
            <GoalDetail goal={selected_goal} onChange={refresh} />
          ) : (
            <p style={{ color: 'var(--text-dim)' }}>← 选择左侧 Goal 查看详情</p>
          )}
        </div>
      </div>
    </div>
  );
}

function GoalDetail({ goal, onChange }: { goal: any; onChange: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const doAction = async (action: 'pause' | 'resume' | 'cancel' | 'complete' | 'setPhase', extra?: any) => {
    setBusy(true);
    setError(null);
    try {
      if (action === 'pause') await api.pauseGoal(goal.id);
      else if (action === 'resume') await api.resumeGoal(goal.id);
      else if (action === 'cancel') await api.cancelGoal(goal.id);
      else if (action === 'complete') await api.completeGoal(goal.id);
      else if (action === 'setPhase') await api.setPhase(goal.id, extra.phase);
      onChange();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h3>详情</h3>
      <div className="card">
        <div className="card-row">
          <div>
            <div style={{ color: 'var(--text-dim)', fontSize: '12px' }}>ID</div>
            <code>{goal.id}</code>
          </div>
          <span className={`badge ${goal.status === 'achieved' ? 'success' : 'warning'}`}>
            {goal.status}
          </span>
        </div>
        <div style={{ marginTop: '12px' }}>
          <div style={{ color: 'var(--text-dim)', fontSize: '12px' }}>描述</div>
          <div>{goal.description}</div>
        </div>
        <div style={{ marginTop: '12px' }}>
          <div style={{ color: 'var(--text-dim)', fontSize: '12px' }}>创建者 / 优先级 / 预算</div>
          <div>{goal.created_by} / {goal.priority} / ${goal.cost_budget_usd}</div>
        </div>
        <div style={{ marginTop: '12px' }}>
          <div style={{ color: 'var(--text-dim)', fontSize: '12px' }}>当前阶段 (11 KernelLoop 阶段之一)</div>
          <div>{goal.current_phase || '-'}</div>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      <h3>控制</h3>
      <div className="card">
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button onClick={() => doAction('pause')} disabled={busy}>⏸ Pause</button>
          <button onClick={() => doAction('resume')} disabled={busy}>▶ Resume</button>
          <button className="danger" onClick={() => doAction('cancel')} disabled={busy}>⨯ Cancel</button>
          <button className="secondary" onClick={() => doAction('complete', true)} disabled={busy}>✓ Complete</button>
        </div>
        <div style={{ marginTop: '12px' }}>
          <label>推进到下一阶段:</label>
          <select
            id="phase-select"
            defaultValue={KERNEL_PHASES[0]}
            style={{ marginLeft: '8px' }}
          >
            {KERNEL_PHASES.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <button
            onClick={() => {
              const sel = document.getElementById('phase-select') as HTMLSelectElement;
              doAction('setPhase', { phase: sel.value });
            }}
            disabled={busy}
            style={{ marginLeft: '8px' }}
          >→ Set Phase</button>
        </div>
      </div>
    </div>
  );
}
