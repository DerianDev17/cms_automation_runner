import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { FlowInfo, ModuleInfo } from '../types';

const flowIcons: Record<string, string> = {
  id_card: '◈',
  layers: '◉',
  settings: '◎',
  'file-text': '◫',
  activity: '◇',
};

export default function Dashboard() {
  const navigate = useNavigate();
  const loadDashboard = useCallback(async () => {
    const [flows, modules, health] = await Promise.all([
      api.flows.list(),
      api.modules.list(),
      api.health(),
    ]);
    return { flows, modules, apiVersion: health.version };
  }, []);
  const { data, error, loading, reload } = useAsyncResource(loadDashboard);
  const flows: FlowInfo[] = data?.flows ?? [];
  const modules: ModuleInfo[] = data?.modules ?? [];
  const apiVersion = data?.apiVersion ?? '—';

  const implementedCount = modules.filter((m) => m.implemented).length;
  const totalCount = modules.length;

  if (loading) {
    return <LoadingState label="Cargando panel de control..." />;
  }

  if (error) {
    return (
      <PageState
        title="No se pudo cargar el panel"
        detail={error}
        tone="danger"
        actionLabel="REINTENTAR"
        onAction={reload}
      />
    );
  }

  return (
    <div className="space-y-10">
      <header>
        <h2 className="text-2xl font-bold text-[var(--color-text-primary)] tracking-tight">
          CMS Automation Runner
        </h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          Panel de control para ejecucion de pruebas automatizadas del Card Management System
        </p>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">Modulos</div>
            <div className="text-3xl font-bold text-[var(--color-accent)] font-mono">{implementedCount}/{totalCount}</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">implementados</div>
          </div>
          <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">Flujos</div>
            <div className="text-3xl font-bold text-[var(--color-info)] font-mono">{flows.length}</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">procesos de negocio</div>
          </div>
          <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">API</div>
            <div className="text-3xl font-bold text-[var(--color-accent)] font-mono">v{apiVersion}</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">REST + WebSocket</div>
          </div>
      </div>

      <section>
        <h3 className="text-lg font-semibold text-[var(--color-text-primary)] mb-4 flex items-center gap-2">
          <span className="text-[var(--color-accent)]">·</span> Procesos
        </h3>
        {flows.length === 0 ? (
          <PageState title="No hay flujos configurados" detail="Agrega un flujo al catalogo para verlo en este panel." />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {flows.map((flow) => (
            <button
              key={flow.id}
              onClick={() => navigate(`/flows/${flow.id}`)}
              className="text-left bg-[var(--color-bg-secondary)] border border-[var(--color-border)] hover:border-[var(--color-accent-dim)] rounded-lg p-5 transition-all duration-200 hover:shadow-[0_0_20px_rgba(0,229,160,0.05)] group"
            >
              <div className="flex items-start justify-between mb-3">
                <span className="text-2xl">{flowIcons[flow.icon] || '◆'}</span>
                <span className="text-[10px] text-[var(--color-text-muted)] font-mono group-hover:text-[var(--color-accent-dim)] transition-colors">
                  {flow.steps.length} pasos
                </span>
              </div>
              <h4 className="text-sm font-semibold text-[var(--color-text-primary)] group-hover:text-[var(--color-accent)] transition-colors">
                {flow.name}
              </h4>
              <p className="text-xs text-[var(--color-text-secondary)] mt-1.5 leading-relaxed">
                {flow.description}
              </p>
              <div className="mt-3 flex flex-wrap gap-1">
                {flow.steps.slice(0, 4).map((s) => (
                  <span key={s.code} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] font-mono">
                    {s.code}
                  </span>
                ))}
                {flow.steps.length > 4 && (
                  <span className="text-[10px] px-1.5 py-0.5 text-[var(--color-text-muted)]">
                    +{flow.steps.length - 4}
                  </span>
                )}
              </div>
            </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
