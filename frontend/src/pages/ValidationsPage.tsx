import { useCallback, useState } from 'react';
import { Link } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { ModuleInfo } from '../types';
import { humanizeLabel } from '../utils/text';

function loadSavedChecks(): Record<string, boolean[]> {
  try {
    const saved = localStorage.getItem('cms_validations_checked');
    return saved ? JSON.parse(saved) : {};
  } catch {
    return {};
  }
}

export default function ValidationsPage() {
  const [selected, setSelected] = useState<string | null>(null);
  const [checked, setChecked] = useState<Record<string, boolean[]>>(loadSavedChecks);
  const loadValidations = useCallback(async () => {
    const [validations, modules] = await Promise.all([
      api.validations.list(),
      api.modules.list(),
    ]);
    return { validations, modules };
  }, []);
  const { data, error, loading, reload } = useAsyncResource(loadValidations);
  const validations = data?.validations ?? [];
  const modules: ModuleInfo[] = data?.modules ?? [];

  const toggleStep = (code: string, stepIndex: number, total: number) => {
    setChecked((prev) => {
      const current = prev[code] || Array(total).fill(false);
      const next = [...current];
      next[stepIndex] = !next[stepIndex];
      const updated = { ...prev, [code]: next };
      localStorage.setItem('cms_validations_checked', JSON.stringify(updated));
      return updated;
    });
  };

  const getProgress = (code: string, total: number): number => {
    const steps = checked[code] || [];
    const done = steps.filter(Boolean).length;
    return total > 0 ? Math.round((done / total) * 100) : 0;
  };

  const resetModule = (code: string) => {
    setChecked((prev) => {
      const updated = { ...prev };
      delete updated[code];
      localStorage.setItem('cms_validations_checked', JSON.stringify(updated));
      return updated;
    });
  };

  const completeModule = (code: string, total: number) => {
    setChecked((prev) => {
      const updated = { ...prev, [code]: Array(total).fill(true) };
      localStorage.setItem('cms_validations_checked', JSON.stringify(updated));
      return updated;
    });
  };

  const effectiveSelected = selected ?? validations[0]?.code ?? null;
  const sel = validations.find((validation) => validation.code === effectiveSelected);
  const selectedModule = modules.find((module) => module.code === sel?.code);
  const automatedValidations = validations.filter((validation) =>
    modules.some((module) => module.code === validation.code && module.implemented),
  ).length;

  if (loading) return <LoadingState label="Cargando validaciones..." />;

  if (error) {
    return (
      <PageState
        title="No se pudieron cargar las validaciones"
        detail={error}
        tone="danger"
        actionLabel="REINTENTAR"
        onAction={reload}
      />
    );
  }

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-accent)]">
            <Icon name="validations" className="h-3.5 w-3.5" />
            Cobertura guiada
          </div>
          <h2 className="text-3xl font-bold tracking-tight">Validaciones del manual CMS</h2>
          <p className="mt-2 max-w-2xl text-sm text-[var(--color-text-secondary)]">
            Controla el checklist manual y abre la automatización disponible para el módulo seleccionado.
          </p>
        </div>
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] px-5 py-3 text-right">
          <p className="font-mono text-xl font-bold text-[var(--color-accent)]">{automatedValidations}/{validations.length}</p>
          <p className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Con runner disponible</p>
        </div>
      </header>

      {validations.length === 0 ? (
        <PageState title="No hay validaciones configuradas" />
      ) : (
      <div className="flex flex-col gap-4 lg:flex-row">
        <div className="flex w-full flex-shrink-0 gap-2 overflow-x-auto pb-1 lg:block lg:w-64 lg:space-y-1 lg:overflow-visible lg:pb-0">
          {validations.map((v) => {
            const pct = getProgress(v.code, v.steps.length);
            return (
              <button
                key={v.code}
                onClick={() => setSelected(v.code)}
                aria-pressed={effectiveSelected === v.code}
                className={`flex min-w-56 items-center justify-between rounded px-3 py-2 text-left text-xs transition-all lg:w-full lg:min-w-0 ${
                  effectiveSelected === v.code
                    ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)] border border-[var(--color-accent-dim)]'
                    : pct === 100
                    ? 'bg-[var(--color-accent)]/5 text-[var(--color-text-secondary)] border border-[var(--color-border)] hover:border-[var(--color-accent-dim)]'
                    : 'bg-[var(--color-bg-secondary)] text-[var(--color-text-secondary)] border border-[var(--color-border)] hover:border-[var(--color-text-muted)]'
                }`}
              >
                <div className="flex items-center gap-2">
                  <span className={`font-mono font-bold text-[11px] ${pct === 100 ? 'text-[var(--color-accent)]' : ''}`}>{v.code}</span>
                  <span className="truncate">{v.name}</span>
                </div>
                {pct > 0 && (
                  <span className={`text-[10px] font-mono ${pct === 100 ? 'text-[var(--color-accent)]' : 'text-[var(--color-text-muted)]'}`}>
                    {pct}%
                  </span>
                )}
              </button>
            );
          })}
        </div>

        <div className="min-w-0 flex-1">
          {sel ? (
            <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-6 space-y-6">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-mono font-bold text-[var(--color-accent)] bg-[var(--color-accent)]/10 px-2 py-0.5 rounded">{sel.code}</span>
                    <h3 className="text-lg font-bold">{humanizeLabel(sel.name)}</h3>
                  </div>
                  <p className="text-sm text-[var(--color-text-secondary)]">{sel.description}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => completeModule(sel.code, sel.steps.length)}
                    className="rounded-md border border-[var(--color-border)] px-3 py-2 text-[10px] font-mono text-[var(--color-info)] transition-colors hover:border-[var(--color-info)]/40"
                  >
                    MARCAR TODO
                  </button>
                  <button
                    type="button"
                    onClick={() => resetModule(sel.code)}
                    className="rounded-md border border-[var(--color-border)] px-3 py-2 text-[10px] font-mono text-[var(--color-text-muted)] transition-colors hover:border-[var(--color-danger)]/35 hover:text-[var(--color-danger)]"
                  >
                    LIMPIAR
                  </button>
                </div>
              </div>

              <div className={`flex flex-col gap-3 rounded-lg border p-4 sm:flex-row sm:items-center sm:justify-between ${selectedModule?.implemented ? 'border-[var(--color-accent)]/20 bg-[var(--color-accent)]/5' : 'border-[var(--color-border)] bg-[var(--color-bg-primary)]/35'}`}>
                <div>
                  <p className={`font-mono text-[10px] uppercase tracking-wider ${selectedModule?.implemented ? 'text-[var(--color-accent)]' : 'text-[var(--color-text-muted)]'}`}>
                    {selectedModule?.implemented ? 'Automatización disponible' : 'Automatización pendiente'}
                  </p>
                  <p className="mt-1 text-xs text-[var(--color-text-secondary)]">
                    {selectedModule?.implemented ? 'Ejecuta los casos pytest asociados y conserva sus evidencias.' : 'Este checklist todavía requiere validación manual.'}
                  </p>
                </div>
                {selectedModule?.implemented && (
                  <Link to={`/modules/${encodeURIComponent(sel.code)}`} className="flex flex-none items-center justify-center gap-2 rounded-md bg-[var(--color-accent)] px-4 py-2.5 text-[10px] font-mono font-bold text-[var(--color-bg-primary)] transition-colors hover:bg-[#20f2b4]">
                    ABRIR RUNNER <Icon name="arrow" className="h-3.5 w-3.5" />
                  </Link>
                )}
              </div>

              <div className="flex items-center gap-3">
                <div className="h-2 flex-1 bg-[var(--color-bg-tertiary)] rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-300"
                    style={{
                      width: `${getProgress(sel.code, sel.steps.length)}%`,
                      backgroundColor: getProgress(sel.code, sel.steps.length) === 100 ? 'var(--color-accent)' : 'var(--color-info)',
                    }}
                  />
                </div>
                <span className="text-xs font-mono text-[var(--color-text-muted)]">
                  {getProgress(sel.code, sel.steps.length)}%
                </span>
              </div>

              <div className="space-y-1">
                <span className="text-[10px] text-[var(--color-text-muted)] uppercase tracking-wider font-mono">Pasos de validación</span>
                {sel.steps.map((step, i) => {
                  const isChecked = (checked[sel.code] || [])[i] || false;
                  return (
                    <label
                      key={i}
                      className={`flex items-start gap-3 p-3 rounded-md cursor-pointer transition-all border ${
                        isChecked
                          ? 'bg-[var(--color-accent)]/5 border-[var(--color-accent-dim)]'
                          : 'bg-[var(--color-bg-tertiary)]/50 border-transparent hover:bg-[var(--color-bg-tertiary)]'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleStep(sel.code, i, sel.steps.length)}
                        className="mt-0.5 accent-[var(--color-accent)] w-4 h-4"
                      />
                      <div className="flex-1">
                        <span className={`text-sm block ${isChecked ? 'text-[var(--color-accent)] line-through' : 'text-[var(--color-text-primary)]'}`}>
                          {i + 1}. {step}
                        </span>
                      </div>
                    </label>
                  );
                })}
              </div>

              <div className="border-t border-[var(--color-border)] pt-4">
                <span className="text-[10px] text-[var(--color-accent-dim)] uppercase tracking-wider font-mono">Resultado esperado</span>
                <p className="text-sm text-[var(--color-accent)] mt-2 font-medium">{sel.expected_result}</p>
              </div>
            </div>
          ) : (
            <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-12 text-center">
              <div className="text-3xl opacity-20 mb-3">✓</div>
              <p className="text-[var(--color-text-muted)] text-sm">Selecciona un módulo para ver sus pasos de validación</p>
              <p className="text-xs text-[var(--color-text-muted)] mt-1">Los pasos están basados en el manual CMS GUIA.pdf</p>
            </div>
          )}
        </div>
      </div>
      )}
    </div>
  );
}
