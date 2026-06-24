/**
 * v7 Web UI — 主 App 组件。
 *
 * 路由(简单 hash router,避免引入 react-router 依赖):
 *   #/            → HomePage(术语 + SLO)
 *   #/goals       → GoalsPage
 *   #/beliefs     → BeliefsPage
 *   #/constraints → ConstraintsPage
 *   #/memory      → MemoryPage
 *   #/hooks       → HooksPage
 *   #/multiagent  → MultiAgentPage
 *   #/cost        → CostPage(SLO 摘要)
 *   #/audit       → AuditPage(audit log + safety)
 */
import { useEffect, useState } from 'react';
import { GoalsPage } from './pages/GoalsPage';
import { BeliefsPage } from './pages/BeliefsPage';
import { ConstraintsPage } from './pages/ConstraintsPage';
import { MemoryPage } from './pages/MemoryPage';
import { HooksPage } from './pages/HooksPage';
import { MultiAgentPage } from './pages/MultiAgentPage';
import { CostPage } from './pages/CostPage';
import { AuditPage } from './pages/AuditPage';
import { HomePage } from './pages/HomePage';
import { CORE_DOMAINS } from './lib/terminology';
import { setAuth, setEndpoint, getEndpoint } from './lib/api';

const PAGES: Record<string, () => JSX.Element> = {
  '': () => <HomePage />,
  'goals': () => <GoalsPage />,
  'beliefs': () => <BeliefsPage />,
  'constraints': () => <ConstraintsPage />,
  'memory': () => <MemoryPage />,
  'hooks': () => <HooksPage />,
  'multiagent': () => <MultiAgentPage />,
  'cost': () => <CostPage />,
  'audit': () => <AuditPage />,
};

const PAGE_TO_DOMAIN: Record<string, string> = {
  '': 'orchestration',
  'goals': 'goal',
  'beliefs': 'belief',
  'constraints': 'constraint',
  'memory': 'memory',
  'hooks': 'hook',
  'multiagent': 'multiagent',
  'cost': 'orchestration',
  'audit': 'orchestration',
};

function getCurrentPage(): string {
  const hash = window.location.hash.replace(/^#\/?/, '').split('/')[0];
  return PAGES[hash] !== undefined ? hash : '';
}

export function App() {
  const [page, setPage] = useState(getCurrentPage());
  const [endpoint, setEndpointState] = useState(getEndpoint());
  const [userId, setUserId] = useState(localStorage.getItem('v7.user') || 'anonymous');
  const [role, setRole] = useState(localStorage.getItem('v7.role') || 'admin');
  const [showSettings, setShowSettings] = useState(false);

  useEffect(() => {
    setAuth(userId, role);
    localStorage.setItem('v7.user', userId);
    localStorage.setItem('v7.role', role);
  }, [userId, role]);

  useEffect(() => {
    const onHashChange = () => setPage(getCurrentPage());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const PageComponent = PAGES[page] || PAGES[''];

  return (
    <div className="app">
      <header className="app-header">
        <h1>v7</h1>
        <nav>
          {CORE_DOMAINS.map(d => {
            const target = pageToHref(d.id);
            return (
              <a
                key={d.id}
                href={target}
                className={PAGE_TO_DOMAIN[page] === d.id ? 'active' : ''}
              >
                {d.icon} {d.name}
              </a>
            );
          })}
        </nav>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ color: 'var(--text-dim)', fontSize: '12px' }}>
            {userId} ({role})
          </span>
          <button className="secondary" onClick={() => setShowSettings(true)}>⚙</button>
        </div>
      </header>
      <main className="app-main">
        <PageComponent />
      </main>

      {showSettings && (
        <div className="modal-backdrop" onClick={() => setShowSettings(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3>设置</h3>
            <div style={{ marginBottom: '12px' }}>
              <label>API endpoint</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={endpoint}
                onChange={e => setEndpointState(e.target.value)}
                onBlur={() => {
                  setEndpoint(endpoint);
                  window.location.reload();
                }}
              />
            </div>
            <div style={{ marginBottom: '12px' }}>
              <label>User ID (开发模式)</label>
              <input
                style={{ width: '100%', marginTop: '4px' }}
                value={userId}
                onChange={e => setUserId(e.target.value)}
              />
            </div>
            <div style={{ marginBottom: '12px' }}>
              <label>Role</label>
              <select
                style={{ width: '100%', marginTop: '4px' }}
                value={role}
                onChange={e => setRole(e.target.value)}
              >
                <option value="viewer">viewer (read-only)</option>
                <option value="editor">editor (read + write)</option>
                <option value="admin">admin (full)</option>
              </select>
            </div>
            <div className="modal-actions">
              <button onClick={() => setShowSettings(false)}>关闭</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function pageToHref(domainId: string): string {
  const map: Record<string, string> = {
    goal: '#/goals',
    belief: '#/beliefs',
    constraint: '#/constraints',
    memory: '#/memory',
    hook: '#/hooks',
    multiagent: '#/multiagent',
    orchestration: '#/cost',
  };
  return map[domainId] || '#/';
}
