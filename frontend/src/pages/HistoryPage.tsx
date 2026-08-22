import { useCallback, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { ExecutionResult } from '../types';
import { formatRunId, humanizeLabel } from '../utils/text';

type StatusFilter = 'ALL' | 'COMPLETO' | 'FAILED' | 'SKIPPED';

const statusFilters: { value: StatusFilter; label: string }[] = [
  { value: 'ALL', label: 'Todos' },
  { value: 'COMPLETO', label: 'Completos' },
  { value: 'FAILED', label: 'Fallidos' },
  { value: 'SKIPPED', label: 'Omitidos/cancelados' },
];

function statusGroup(status: string): Exclude<StatusFilter, 'ALL'> {
  if (status === 'COMPLETO') return 'COMPLETO';
  if (status === 'SKIPPED' || status === 'CANCELLED') return 'SKIPPED';
  return 'FAILED';
}

function statusClass(status: string): string {
  if (status === 'COMPLETO') return 'border-[var(--color-accent)]/20 bg-[var(--color-accent)]/8 text-[var(--color-accent)]';
  if (status === 'SKIPPED' || status === 'CANCELLED') return 'border-[var(--color-warning)]/20 bg-[var(--color-warning)]/8 text-[var(--color-warning)]';
  return 'border-[var(--color-danger)]/20 bg-[var(--color-danger)]/8 text-[var(--color-danger)]';
}

function executionTime(item: ExecutionResult): string {
  if (!item.timestamp) return formatRunId(item.run_id);
  const parsed = new Date(item.timestamp);
  if (Number.isNaN(parsed.getTime())) return formatRunId(item.run_id);
  return parsed.toLocaleString('es-EC', { dateStyle: 'medium', timeStyle: 'medium' });
}

export default function HistoryPage() {
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState<StatusFilter>('ALL');
  const loadHistory = useCallback(async () => {
    const history = await api.executions.history(100);
    return [...history].reverse();
  }, []);
  const { data, error, loading, reload } = useAsyncResource(loadHistory);
  const history = useMemo(() => data ?? [], [data]);

  const filteredHistory = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase('es');
    return history.filter((item) => {
      const matchesStatus = status === 'ALL' || statusGroup(item.status) === status;
      const matchesQuery = !normalizedQuery
        || `${item.module_code} ${item.run_id} ${item.case_id ?? ''}`.toLocaleLowerCase('es').includes(normalizedQuery);
      return matchesStatus && matchesQuery;
    });
  }, [history, query, status]);

  const successful = history.filter((item) => item.status === 'COMPLETO').length;
  const failed = history.filter((item) => statusGroup(item.status) === 'FAILED').length;

  if (loading) return <LoadingState label="Cargando historial..." />;

  if (error) {
    return (
      <PageState
        title="No se pudo cargar el historial"
        detail={error}
        tone="danger"
        actionLabel="REINTENTAR"
        onAction={reload}
      />
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-accent)]">
            <Icon name="history" className="h-3.5 w-3.5" />
            Registro persistente
          </div>
          <h2 className="text-3xl font-bold tracking-tight">Historial de ejecuciones</h2>
          <p className="mt-2 text-sm text-[var(--color-text-secondary)]">Consulta resultados, abre evidencias o repite una automatización.</p>
        </div>
        <button
          type="button"
          onClick={reload}
          className="rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-secondary)] px-4 py-2.5 text-xs font-mono text-[var(--color-text-secondary)] transition-colors hover:border-[var(--color-accent)]/35 hover:text-[var(--color-accent)]"
        >
          ↻ ACTUALIZAR
        </button>
      </header>

      <section className="grid grid-cols-3 gap-3">
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-4">
          <p className="font-mono text-2xl font-bold">{history.length}</p>
          <p className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Ejecuciones</p>
        </div>
        <div className="rounded-xl border border-[var(--color-accent)]/15 bg-[var(--color-accent)]/5 p-4">
          <p className="font-mono text-2xl font-bold text-[var(--color-accent)]">{successful}</p>
          <p className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Completas</p>
        </div>
        <div className="rounded-xl border border-[var(--color-danger)]/15 bg-[var(--color-danger)]/5 p-4">
          <p className="font-mono text-2xl font-bold text-[var(--color-danger)]">{failed}</p>
          <p className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Con error</p>
        </div>
      </section>

      <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/75 p-3 sm:flex sm:items-center sm:justify-between sm:gap-4">
        <div className="relative flex-1 sm:max-w-md">
          <Icon name="search" className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--color-text-muted)]" />
          <label htmlFor="history-search" className="sr-only">Buscar ejecución</label>
          <input
            id="history-search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Buscar módulo, caso o run ID"
            className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/70 py-2.5 pl-10 pr-3 text-sm placeholder:text-[var(--color-text-muted)]"
          />
        </div>
        <div className="mt-3 flex gap-1 overflow-x-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 p-1 sm:mt-0" role="group" aria-label="Filtrar por estado">
          {statusFilters.map((option) => (
            <button
              key={option.value}
              type="button"
              aria-pressed={status === option.value}
              onClick={() => setStatus(option.value)}
              className={`whitespace-nowrap rounded-md px-3 py-2 text-[11px] transition-colors ${status === option.value ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-primary)]' : 'text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]'}`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </section>

      {history.length === 0 ? (
        <PageState title="Aún no hay ejecuciones" detail="Ejecuta un caso desde Módulos, Flujos o Excel para crear el primer registro." />
      ) : filteredHistory.length === 0 ? (
        <PageState title="No hay resultados con estos filtros" actionLabel="LIMPIAR FILTROS" onAction={() => { setQuery(''); setStatus('ALL'); }} />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]">
          <div className="divide-y divide-[var(--color-border)]">
            {filteredHistory.map((item) => (
              <article key={`${item.run_id}-${item.module_code}`} className="grid gap-4 p-4 transition-colors hover:bg-[var(--color-bg-hover)]/45 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:px-5">
                <div className="flex min-w-0 items-start gap-4">
                  <div className={`mt-0.5 grid h-10 w-10 flex-none place-items-center rounded-lg border font-mono text-[10px] font-bold ${statusClass(item.status)}`}>
                    {item.returncode}
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-sm font-bold text-[var(--color-text-primary)]">{item.module_code}</span>
                      <span className={`rounded-full border px-2 py-0.5 font-mono text-[9px] ${statusClass(item.status)}`}>{item.status}</span>
                    </div>
                    <p className="mt-1 truncate text-xs text-[var(--color-text-secondary)]">{item.case_id ? humanizeLabel(item.case_id.replace(/^test_/, '')) : 'Todos los casos del módulo'}</p>
                    <p className="mt-1 font-mono text-[10px] text-[var(--color-text-muted)]">{executionTime(item)} · {formatRunId(item.run_id)}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2 pl-14 sm:pl-0">
                  <Link to={`/evidence?run=${encodeURIComponent(item.run_id)}`} className="rounded-md border border-[var(--color-border)] px-3 py-2 text-[10px] font-mono text-[var(--color-info)] transition-colors hover:border-[var(--color-info)]/40 hover:bg-[var(--color-info)]/5">
                    EVIDENCIAS
                  </Link>
                  <Link to={`/modules/${encodeURIComponent(item.module_code)}`} className="flex items-center gap-1.5 rounded-md border border-[var(--color-accent)]/20 bg-[var(--color-accent)]/7 px-3 py-2 text-[10px] font-mono text-[var(--color-accent)] transition-colors hover:border-[var(--color-accent)]/45">
                    REPETIR <Icon name="arrow" className="h-3 w-3" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
