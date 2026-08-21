import { NavLink } from 'react-router-dom';
import type { ApiHealthState } from '../../hooks/useApiHealth';
import ApiStatus from './ApiStatus';

const navItems = [
  { to: '/', label: 'Dashboard', icon: '◆' },
  { to: '/flows', label: 'Flujos', icon: '◎' },
  { to: '/modules', label: 'Modulos', icon: '◫' },
  { to: '/excel', label: 'Subir Excel', icon: '⬆' },
  { to: '/history', label: 'Historial', icon: '◷' },
  { to: '/evidence', label: 'Evidencias', icon: '◉' },
  { to: '/validations', label: 'Validaciones', icon: '✓' },
];

interface SidebarProps {
  apiHealth: ApiHealthState;
}

export default function Sidebar({ apiHealth }: SidebarProps) {
  return (
    <aside className="fixed inset-x-0 bottom-0 z-50 flex h-[4.75rem] flex-col overflow-hidden border-t border-[var(--color-border)] bg-[var(--color-bg-secondary)]/96 shadow-[0_-16px_40px_rgba(0,0,0,0.28)] backdrop-blur-xl lg:inset-y-0 lg:left-0 lg:right-auto lg:h-screen lg:w-64 lg:border-r lg:border-t-0 lg:shadow-none">
      <div className="hidden border-b border-[var(--color-border)] px-6 py-7 lg:block">
        <h1 className="font-mono text-sm font-bold uppercase tracking-[0.27em] text-[var(--color-accent)]">
          CMS Runner
        </h1>
        <div className="mt-2 flex items-center justify-between text-[9px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">
          <span>Control QA</span>
          <span>{apiHealth.version ? `v${apiHealth.version}` : 'v—'}</span>
        </div>
      </div>
      <nav className="flex flex-1 items-stretch gap-1 overflow-x-auto px-2 py-2 lg:block lg:space-y-1 lg:overflow-visible lg:px-3 lg:py-5" aria-label="Navegacion principal">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex min-w-[4.6rem] flex-1 flex-col items-center justify-center gap-1 rounded-md px-2 py-2 text-[10px] transition-all duration-150 lg:min-w-0 lg:flex-none lg:flex-row lg:justify-start lg:gap-3 lg:px-3 lg:py-2.5 lg:text-sm ${
                isActive
                  ? 'bg-[var(--color-bg-tertiary)] font-semibold text-[var(--color-accent)] shadow-[inset_0_0_0_1px_var(--color-border)]'
                  : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-hover)]'
              }`
            }
          >
            <span className="w-5 text-center text-xs" aria-hidden="true">{item.icon}</span>
            <span className="whitespace-nowrap">{item.label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="hidden border-t border-[var(--color-border)] px-6 py-5 lg:block">
        <ApiStatus connection={apiHealth.connection} onRetry={apiHealth.refresh} />
      </div>
    </aside>
  );
}
