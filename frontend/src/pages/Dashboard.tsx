import { useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { ExecutionResult, FlowInfo, ModuleInfo } from '../types';
import { executionOutcome } from '../utils/executionStatus';
import { formatRunId, humanizeLabel } from '../utils/text';

const flowIcons: Record<string, string> = {
  'id-card': '◈',
  layers: '◉',
  settings: '◎',
  'file-text': '◫',
  activity: '◇',
};

const quickActions: { to: string; title: string; detail: string; icon: IconName }[] = [
  { to: '/modules', title: 'Ejecutar módulo', detail: 'Selecciona un caso automatizado', icon: 'modules' },
  { to: '/excel', title: 'Crear plan desde Excel', detail: 'Agrupa y ejecuta módulos en lote', icon: 'upload' },
  { to: '/validations', title: 'Revisar cobertura', detail: 'Conecta el manual con el runner', icon: 'validations' },
];

function resultTone(status: string): string {
  const outcome = executionOutcome(status);
  if (outcome === 'success') return 'bg-[var(--color-accent)] text-[var(--color-accent)]';
  if (outcome === 'warning') return 'bg-[var(--color-warning)] text-[var(--color-warning)]';
  return 'bg-[var(--color-danger)] text-[var(--color-danger)]';
}

export default function Dashboard() {
  const navigate = useNavigate();
  const loadDashboard = useCallback(async () => {
    const [flows, modules, health, history] = await Promise.all([
      api.flows.list(),
      api.modules.list(),
      api.health(),
      api.executions.history(5).catch((): ExecutionResult[] => []),
    ]);
    return { flows, modules, apiVersion: health.version, history: [...history].reverse() };
  }, []);
  const { data, error, loading, reload } = useAsyncResource(loadDashboard);
  const flows: FlowInfo[] = data?.flows ?? [];
  const modules: ModuleInfo[] = data?.modules ?? [];
  const history: ExecutionResult[] = data?.history ?? [];
  const apiVersion = data?.apiVersion ?? '—';

  const implementedCount = modules.filter((module) => module.implemented).length;
  const readiness = modules.length > 0 ? Math.round((implementedCount / modules.length) * 100) : 0;

  if (loading) return <LoadingState label="Cargando panel de control..." />;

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
    <div className="space-y-8">
      <header className="relative overflow-hidden rounded-2xl border border-[var(--color-border)] bg-[linear-gradient(120deg,rgba(17,24,32,0.98),rgba(10,18,24,0.9))] px-6 py-7 sm:px-8 sm:py-9">
        <div className="pointer-events-none absolute -right-20 -top-28 h-72 w-72 rounded-full border border-[var(--color-accent)]/10" />
        <div className="relative flex flex-col gap-7 xl:flex-row xl:items-end xl:justify-between">
          <div className="max-w-2xl">
            <div className="mb-3 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.2em] text-[var(--color-accent)]">
              <span className="h-px w-6 bg-[var(--color-accent)]/70" />
              Centro de automatización
            </div>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">CMS Automation Runner</h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-[var(--color-text-secondary)]">
              Ejecuta casos, procesa guiones Excel y sigue los resultados desde un único espacio operativo.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/modules" className="flex items-center gap-2 rounded-lg bg-[var(--color-accent)] px-4 py-3 text-xs font-mono font-bold text-[var(--color-bg-primary)] transition-colors hover:bg-[#20f2b4]">
              NUEVA EJECUCIÓN <Icon name="arrow" className="h-3.5 w-3.5" />
            </Link>
            <Link to="/history" className="rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/50 px-4 py-3 text-xs font-mono text-[var(--color-text-secondary)] transition-colors hover:border-[var(--color-info)]/35 hover:text-[var(--color-info)]">
              VER HISTORIAL
            </Link>
          </div>
        </div>
      </header>

      <section className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[9px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">Cobertura de módulos</p>
              <p className="mt-2 font-mono text-3xl font-bold text-[var(--color-accent)]">{readiness}%</p>
            </div>
            <span className="font-mono text-[10px] text-[var(--color-text-muted)]">{implementedCount}/{modules.length}</span>
          </div>
          <div className="mt-4 h-1 overflow-hidden rounded-full bg-[var(--color-bg-tertiary)]">
            <div className="h-full rounded-full bg-[var(--color-accent)]" style={{ width: `${readiness}%` }} />
          </div>
        </div>
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5">
          <p className="text-[9px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">Flujos disponibles</p>
          <p className="mt-2 font-mono text-3xl font-bold text-[var(--color-info)]">{flows.length.toString().padStart(2, '0')}</p>
          <p className="mt-2 text-xs text-[var(--color-text-secondary)]">Procesos secuenciales configurados</p>
        </div>
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5">
          <p className="text-[9px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">Servicio local</p>
          <div className="mt-2 flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-[var(--color-accent)] shadow-[0_0_10px_rgba(48,224,164,0.55)]" />
            <p className="font-mono text-2xl font-bold">v{apiVersion}</p>
          </div>
          <p className="mt-2 text-xs text-[var(--color-text-secondary)]">API operativa y lista para ejecutar</p>
        </div>
      </section>

      <section>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold">Acciones rápidas</h3>
            <p className="mt-1 text-xs text-[var(--color-text-muted)]">Elige cómo quieres iniciar la automatización.</p>
          </div>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {quickActions.map((action) => (
            <Link key={action.to} to={action.to} className="group flex items-center gap-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-4 transition-all hover:-translate-y-0.5 hover:border-[var(--color-accent)]/35">
              <span className="grid h-10 w-10 flex-none place-items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/50 text-[var(--color-accent)]">
                <Icon name={action.icon} className="h-[18px] w-[18px]" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-semibold">{action.title}</span>
                <span className="mt-1 block text-[11px] text-[var(--color-text-muted)]">{action.detail}</span>
              </span>
              <Icon name="arrow" className="h-4 w-4 text-[var(--color-text-muted)] transition-transform group-hover:translate-x-0.5 group-hover:text-[var(--color-accent)]" />
            </Link>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,0.8fr)]">
        <section>
          <div className="mb-4 flex items-end justify-between">
            <div>
              <h3 className="text-lg font-semibold">Procesos de negocio</h3>
              <p className="mt-1 text-xs text-[var(--color-text-muted)]">Ejecuta módulos en secuencia.</p>
            </div>
            <Link to="/flows" className="text-[10px] font-mono text-[var(--color-info)] hover:underline">VER TODOS →</Link>
          </div>
          {flows.length === 0 ? (
            <PageState title="No hay flujos configurados" />
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {flows.slice(0, 4).map((flow) => (
                <button key={flow.id} type="button" onClick={() => navigate(`/flows/${flow.id}`)} className="group rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-4 text-left transition-all hover:border-[var(--color-accent)]/35">
                  <div className="flex items-start justify-between">
                    <span className="text-xl text-[var(--color-accent)]">{flowIcons[flow.icon] || '◆'}</span>
                    <span className="font-mono text-[9px] text-[var(--color-text-muted)]">{flow.steps.length} PASOS</span>
                  </div>
                  <h4 className="mt-3 text-sm font-semibold transition-colors group-hover:text-[var(--color-accent)]">{humanizeLabel(flow.name)}</h4>
                  <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-[var(--color-text-muted)]">{flow.description}</p>
                  <div className="mt-3 flex flex-wrap gap-1">
                    {flow.steps.slice(0, 5).map((step) => (
                      <span key={step.code} className="rounded bg-[var(--color-bg-tertiary)] px-1.5 py-0.5 font-mono text-[9px] text-[var(--color-text-muted)]">{step.code}</span>
                    ))}
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        <section>
          <div className="mb-4 flex items-end justify-between">
            <div>
              <h3 className="text-lg font-semibold">Actividad reciente</h3>
              <p className="mt-1 text-xs text-[var(--color-text-muted)]">Últimos resultados persistidos.</p>
            </div>
            <Link to="/history" className="text-[10px] font-mono text-[var(--color-info)] hover:underline">HISTORIAL →</Link>
          </div>
          {history.length === 0 ? (
            <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-8 text-center">
              <p className="text-xs text-[var(--color-text-muted)]">Aún no hay ejecuciones registradas.</p>
              <Link to="/modules" className="mt-3 inline-block text-[10px] font-mono text-[var(--color-accent)] hover:underline">EJECUTAR PRIMER CASO →</Link>
            </div>
          ) : (
            <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]">
              {history.map((item) => (
                <Link key={`${item.run_id}-${item.module_code}`} to={`/evidence?run=${encodeURIComponent(item.run_id)}`} className="group flex items-center gap-3 border-b border-[var(--color-border)] px-4 py-3 last:border-b-0 hover:bg-[var(--color-bg-hover)]/45">
                  <span className={`h-2 w-2 flex-none rounded-full ${resultTone(item.status).split(' ')[0]}`} />
                  <span className="min-w-0 flex-1">
                    <span className="block font-mono text-xs font-bold">{item.module_code}</span>
                    <span className="mt-0.5 block truncate text-[10px] text-[var(--color-text-muted)]">{item.case_id ? humanizeLabel(item.case_id.replace(/^test_/, '')) : 'Suite completa'}</span>
                  </span>
                  <span className="text-right">
                    <span className={`block font-mono text-[9px] ${resultTone(item.status).split(' ')[1]}`}>{item.status}</span>
                    <span className="mt-0.5 block font-mono text-[9px] text-[var(--color-text-muted)]">{formatRunId(item.run_id)}</span>
                  </span>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
