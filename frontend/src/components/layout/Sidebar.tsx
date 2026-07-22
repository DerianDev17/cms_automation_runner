import { NavLink } from 'react-router-dom';

const navItems = [
  { to: '/', label: 'Dashboard', icon: '◆' },
  { to: '/flows', label: 'Flujos', icon: '◎' },
  { to: '/modules', label: 'Modulos', icon: '◫' },
  { to: '/excel', label: 'Subir Excel', icon: '⬆' },
  { to: '/history', label: 'Historial', icon: '◷' },
  { to: '/evidence', label: 'Evidencias', icon: '◉' },
  { to: '/validations', label: 'Validaciones', icon: '✓' },
];

export default function Sidebar() {
  return (
    <aside className="w-56 h-screen fixed left-0 top-0 flex flex-col border-r border-[var(--color-border)] bg-[var(--color-bg-secondary)] z-50">
      <div className="px-5 py-6 border-b border-[var(--color-border)]">
        <h1 className="text-sm font-bold tracking-[0.25em] uppercase text-[var(--color-accent)] font-mono">
          CMS Runner
        </h1>
        <span className="text-[10px] text-[var(--color-text-muted)] tracking-wider block mt-0.5">
          v2.0
        </span>
      </div>
      <nav className="flex-1 py-4 px-3 space-y-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm transition-all duration-150 ${
                isActive
                  ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-accent)] font-semibold shadow-[inset_0_0_0_1px_var(--color-border)]'
                  : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-hover)]'
              }`
            }
          >
            <span className="text-xs w-5 text-center">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="px-5 py-4 border-t border-[var(--color-border)]">
        <div className="flex items-center gap-2 text-xs text-[var(--color-text-muted)]">
          <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-accent)] animate-pulse" />
          API conectada
        </div>
      </div>
    </aside>
  );
}
