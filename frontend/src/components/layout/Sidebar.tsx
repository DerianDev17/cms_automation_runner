import { NavLink } from 'react-router-dom';
import type { ApiHealthState } from '../../hooks/useApiHealth';
import { Icon, type IconName } from '../ui/Icon';
import ApiStatus from './ApiStatus';

const navItems: { to: string; label: string; icon: IconName }[] = [
  { to: '/', label: 'Dashboard', icon: 'dashboard' },
  { to: '/flows', label: 'Flujos', icon: 'flows' },
  { to: '/modules', label: 'Módulos', icon: 'modules' },
  { to: '/excel', label: 'Subir Excel', icon: 'upload' },
  { to: '/history', label: 'Historial', icon: 'history' },
  { to: '/evidence', label: 'Evidencias', icon: 'evidence' },
  { to: '/validations', label: 'Validaciones', icon: 'validations' },
  { to: '/assistant', label: 'Asistente', icon: 'assistant' },
];

interface SidebarProps {
  apiHealth: ApiHealthState;
}

export default function Sidebar({ apiHealth }: SidebarProps) {
  return (
    <aside className="fixed inset-x-0 bottom-0 z-50 flex h-[4.75rem] flex-col overflow-hidden border-t border-[var(--color-border)] bg-[var(--color-bg-secondary)]/96 shadow-[0_-16px_40px_rgba(0,0,0,0.28)] backdrop-blur-xl lg:inset-y-0 lg:left-0 lg:right-auto lg:h-screen lg:w-72 lg:border-r lg:border-t-0 lg:bg-[#0d141b]/96 lg:shadow-[18px_0_60px_rgba(0,0,0,0.18)]">
      <div className="relative hidden overflow-hidden border-b border-[var(--color-border)] px-6 py-7 lg:block">
        <div className="absolute -right-8 -top-10 h-28 w-28 rounded-full border border-[var(--color-accent)]/10" />
        <div className="relative flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl border border-[var(--color-accent)]/25 bg-[var(--color-accent)]/8 shadow-[inset_0_0_18px_rgba(48,224,164,0.06)]">
            <span className="font-mono text-sm font-bold text-[var(--color-accent)]">CM</span>
          </div>
          <div>
            <h1 className="font-mono text-[13px] font-bold uppercase tracking-[0.2em] text-[var(--color-text-primary)]">
              CMS Runner
            </h1>
            <p className="mt-1 text-[9px] uppercase tracking-[0.2em] text-[var(--color-text-muted)]">Automation console</p>
          </div>
        </div>
        <span className="absolute right-5 top-5 rounded-full border border-[var(--color-border)] bg-[var(--color-bg-primary)]/60 px-2 py-0.5 font-mono text-[9px] text-[var(--color-text-muted)]">
          {apiHealth.version ? `v${apiHealth.version}` : 'v—'}
        </span>
      </div>
      <nav className="flex flex-1 items-stretch gap-1 overflow-x-auto px-2 py-2 lg:block lg:space-y-1 lg:overflow-visible lg:px-4 lg:py-6" aria-label="Navegación principal">
        <p className="mb-3 hidden px-3 text-[9px] font-semibold uppercase tracking-[0.22em] text-[var(--color-text-muted)] lg:block">Espacio de trabajo</p>
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `group relative flex min-w-[4.6rem] flex-1 flex-col items-center justify-center gap-1 rounded-lg px-2 py-2 text-[10px] transition-all duration-200 lg:min-w-0 lg:flex-none lg:flex-row lg:justify-start lg:gap-3 lg:px-3 lg:py-3 lg:text-sm ${
                isActive
                  ? 'bg-[var(--color-accent)]/8 font-semibold text-[var(--color-accent)] shadow-[inset_0_0_0_1px_rgba(48,224,164,0.14)]'
                  : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-hover)]/70 hover:text-[var(--color-text-primary)]'
              }`
            }
          >
            {({ isActive }) => (
              <>
                <span className={`absolute left-0 hidden h-5 w-0.5 rounded-full bg-[var(--color-accent)] transition-opacity lg:block ${isActive ? 'opacity-100' : 'opacity-0'}`} />
                <Icon name={item.icon} className="h-[18px] w-[18px] transition-transform duration-200 group-hover:scale-105" />
                <span className="whitespace-nowrap">{item.label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="hidden border-t border-[var(--color-border)] p-4 lg:block">
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 px-4 py-3">
          <ApiStatus connection={apiHealth.connection} onRetry={apiHealth.refresh} />
          <div className="mt-2 flex items-center justify-between gap-3">
            <p className="text-[10px] leading-relaxed text-[var(--color-text-muted)]">
              {apiHealth.environment || 'Entorno local'} · ejecución controlada
            </p>
            {apiHealth.authRequired && (
              <button
                type="button"
                onClick={() => void apiHealth.logout()}
                className="font-mono text-[9px] text-[var(--color-text-muted)] transition-colors hover:text-[var(--color-danger)]"
              >
                SALIR
              </button>
            )}
          </div>
        </div>
      </div>
    </aside>
  );
}
