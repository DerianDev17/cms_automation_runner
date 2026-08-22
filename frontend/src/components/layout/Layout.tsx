import { Outlet } from 'react-router-dom';
import { useApiHealth } from '../../hooks/useApiHealth';
import RunnerAccessPage from '../auth/RunnerAccessPage';
import ApiStatus from './ApiStatus';
import Sidebar from './Sidebar';

export default function Layout() {
  const apiHealth = useApiHealth();

  if (apiHealth.connection === 'checking' || apiHealth.connection === 'locked') {
    return (
      <RunnerAccessPage
        checking={apiHealth.connection === 'checking'}
        onAuthenticated={apiHealth.refresh}
      />
    );
  }

  return (
    <div className="min-h-screen">
      <Sidebar apiHealth={apiHealth} />
      <div className="lg:ml-72">
        <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-[var(--color-border)] bg-[var(--color-bg-primary)]/92 px-4 backdrop-blur-xl lg:hidden">
          <div>
            <span className="font-mono text-[11px] font-bold uppercase tracking-[0.24em] text-[var(--color-accent)]">
              CMS Runner
            </span>
            <span className="ml-2 text-[9px] text-[var(--color-text-muted)]">CONTROL QA</span>
          </div>
          <ApiStatus connection={apiHealth.connection} onRetry={apiHealth.refresh} />
        </header>
        <main className="min-h-screen px-4 pb-28 pt-6 sm:px-6 lg:px-9 lg:pb-12 lg:pt-8 xl:px-12">
          <div className="mx-auto w-full max-w-[1680px]">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
