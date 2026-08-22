import { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CredentialsForm } from '../components/execution/CredentialsForm';
import { DEFAULT_CREDENTIALS, executionCredentialsError } from '../components/execution/executionForm';
import { Icon } from '../components/ui/Icon';
import { api, getErrorMessage } from '../services/api';
import { pollExecutionJob } from '../services/executionJobs';
import type { Credentials, ExcelPreviewCase, ExecutionJobState, ExecutionResult } from '../types';
import { executionOutcome } from '../utils/executionStatus';
import { humanizeLabel } from '../utils/text';

interface AutomationPlanItem {
  moduleCode: string;
  cases: ExcelPreviewCase[];
}

type PlanExecutionState = 'PENDING' | ExecutionJobState | 'ERROR';

interface PlanExecutionItem {
  moduleCode: string;
  state: PlanExecutionState;
  jobId?: string;
  result?: ExecutionResult;
  error?: string;
}

const BATCH_WORKERS = 2;
const TERMINAL_PLAN_STATES = new Set<PlanExecutionState>(['COMPLETED', 'FAILED', 'CANCELLED', 'ERROR']);

const PLAN_STATE_LABELS: Record<PlanExecutionState, string> = {
  PENDING: 'Pendiente',
  QUEUED: 'En cola',
  RUNNING: 'Ejecutando',
  CANCELLING: 'Cancelando',
  COMPLETED: 'Completado',
  FAILED: 'Fallido',
  CANCELLED: 'Cancelado',
  ERROR: 'Error',
};

function planStateClass(item: PlanExecutionItem): string {
  if (item.result) {
    const outcome = executionOutcome(item.result.status);
    if (outcome === 'success') return 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]';
    if (outcome === 'warning') return 'bg-[var(--color-warning)]/10 text-[var(--color-warning)]';
    return 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]';
  }
  if (item.state === 'PENDING') return 'bg-[var(--color-bg-hover)] text-[var(--color-text-muted)]';
  if (item.state === 'QUEUED' || item.state === 'RUNNING' || item.state === 'CANCELLING') return 'bg-[var(--color-warning)]/10 text-[var(--color-warning)]';
  if (item.state === 'CANCELLED') return 'bg-[var(--color-warning)]/10 text-[var(--color-warning)]';
  return 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]';
}

function buildAutomationPlan(cases: ExcelPreviewCase[]): AutomationPlanItem[] {
  const modules = new Map<string, ExcelPreviewCase[]>();
  for (const testCase of cases) {
    if (!testCase.implemented || !testCase.module) continue;
    const moduleCode = testCase.module.toUpperCase();
    const moduleCases = modules.get(moduleCode) ?? [];
    moduleCases.push(testCase);
    modules.set(moduleCode, moduleCases);
  }
  return [...modules.entries()].map(([moduleCode, moduleCases]) => ({
    moduleCode,
    cases: moduleCases,
  }));
}

export default function ExcelRunnerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [credentials, setCredentials] = useState<Credentials>(DEFAULT_CREDENTIALS);
  const [cases, setCases] = useState<ExcelPreviewCase[]>([]);
  const [selectedModules, setSelectedModules] = useState<Set<string>>(new Set());
  const [executionPlan, setExecutionPlan] = useState<PlanExecutionItem[]>([]);
  const [previewing, setPreviewing] = useState(false);
  const [running, setRunning] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const batchControllerRef = useRef<AbortController | null>(null);
  const activeJobIdsRef = useRef(new Set<string>());
  const automationPlan = useMemo(() => buildAutomationPlan(cases), [cases]);

  const chooseFile = (candidate: File | null) => {
    if (!candidate) return;
    if (!candidate.name.toLocaleLowerCase('es').endsWith('.xlsx')) {
      setStatusMessage('Error: selecciona un archivo Excel con extensión .xlsx');
      return;
    }
    setFile(candidate);
    setCases([]);
    setSelectedModules(new Set());
    setExecutionPlan([]);
    setStatusMessage('Archivo listo para analizar');
  };

  const loadExcel = async () => {
    if (!file) return;
    setPreviewing(true);
    setStatusMessage('Analizando el guion de pruebas...');
    try {
      const response = await api.excel.preview(file);
      const plan = buildAutomationPlan(response.cases);
      setCases(response.cases);
      setSelectedModules(new Set(plan.map((item) => item.moduleCode)));
      setExecutionPlan([]);
      setStatusMessage(`${response.total} casos detectados · ${plan.length} módulos ejecutables`);
    } catch (error: unknown) {
      setStatusMessage(`Error: ${getErrorMessage(error)}`);
    } finally {
      setPreviewing(false);
    }
  };

  const toggleModule = (moduleCode: string) => {
    setSelectedModules((current) => {
      const next = new Set(current);
      if (next.has(moduleCode)) next.delete(moduleCode);
      else next.add(moduleCode);
      return next;
    });
  };

  const toggleAll = () => {
    const allSelected = selectedModules.size === automationPlan.length;
    setSelectedModules(allSelected ? new Set() : new Set(automationPlan.map((item) => item.moduleCode)));
  };

  const runSelected = async () => {
    const credentialError = executionCredentialsError(credentials);
    if (credentialError) {
      setStatusMessage(`Error: ${credentialError}`);
      return;
    }
    const modules = automationPlan
      .filter((item) => selectedModules.has(item.moduleCode))
      .map((item) => ({ module_code: item.moduleCode, credentials }));
    if (modules.length === 0) return;

    const controller = new AbortController();
    batchControllerRef.current = controller;
    activeJobIdsRef.current.clear();
    setRunning(true);
    setExecutionPlan(modules.map((module) => ({ moduleCode: module.module_code, state: 'PENDING' })));
    setStatusMessage(`Preparando ${modules.length} módulos · hasta ${BATCH_WORKERS} en paralelo`);

    let nextModuleIndex = 0;
    const updateItem = (moduleCode: string, update: Partial<PlanExecutionItem>) => {
      setExecutionPlan((current) => current.map((item) => (
        item.moduleCode === moduleCode ? { ...item, ...update } : item
      )));
    };

    const runWorker = async () => {
      while (!controller.signal.aborted) {
        const moduleIndex = nextModuleIndex;
        nextModuleIndex += 1;
        const request = modules[moduleIndex];
        if (!request) return;

        let activeJobId = '';
        try {
          const createdJob = await api.executions.start(request);
          activeJobId = createdJob.job_id;
          activeJobIdsRef.current.add(createdJob.job_id);
          updateItem(request.module_code, { state: createdJob.state, jobId: createdJob.job_id });
          if (controller.signal.aborted) {
            updateItem(request.module_code, { state: 'CANCELLED' });
            await api.executions.cancel(createdJob.job_id);
            return;
          }
          const completedJob = await pollExecutionJob(createdJob.job_id, {
            initialJob: createdJob,
            signal: controller.signal,
            onUpdate: (job) => updateItem(request.module_code, {
              state: controller.signal.aborted && !TERMINAL_PLAN_STATES.has(job.state)
                ? 'CANCELLED'
                : job.state,
            }),
          });
          if (!completedJob) return;
          updateItem(request.module_code, {
            state: completedJob.state,
            result: completedJob.result,
            error: completedJob.error,
          });
        } catch (error: unknown) {
          if (controller.signal.aborted) return;
          updateItem(request.module_code, { state: 'ERROR', error: getErrorMessage(error) });
        } finally {
          if (activeJobId) activeJobIdsRef.current.delete(activeJobId);
        }
      }
    };

    try {
      const workerCount = Math.min(BATCH_WORKERS, modules.length);
      await Promise.all(Array.from({ length: workerCount }, () => runWorker()));
      if (!controller.signal.aborted) {
        setStatusMessage('Plan finalizado · revisa el resultado de cada módulo');
      }
    } finally {
      activeJobIdsRef.current.clear();
      batchControllerRef.current = null;
      setRunning(false);
    }
  };

  const cancelPlan = async () => {
    const controller = batchControllerRef.current;
    if (!controller || controller.signal.aborted) return;
    setStatusMessage('Cancelando las ejecuciones activas...');
    controller.abort();
    const activeJobIds = [...activeJobIdsRef.current];
    await Promise.allSettled(activeJobIds.map((jobId) => api.executions.cancel(jobId)));
    activeJobIdsRef.current.clear();
    setExecutionPlan((current) => current.map((item) => (
      TERMINAL_PLAN_STATES.has(item.state) ? item : { ...item, state: 'CANCELLED' }
    )));
    setStatusMessage('Plan cancelado');
  };

  const pendingCount = cases.filter((testCase) => !testCase.implemented).length;
  const isError = statusMessage.startsWith('Error:');

  return (
    <div className="space-y-7">
      <header>
        <div className="mb-2 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-accent)]">
          <Icon name="upload" className="h-3.5 w-3.5" />
          Automatización por lote
        </div>
        <h2 className="text-3xl font-bold tracking-tight">Ejecutar desde Excel</h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--color-text-secondary)]">
          Convierte el guion de pruebas en un plan seleccionable. Cada módulo se ejecuta una sola vez, aunque aparezca en varias filas.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(340px,0.75fr)_minmax(0,1.25fr)]">
        <div className="space-y-4">
          <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-sm font-semibold">1. Contexto CMS</h3>
              <span className="font-mono text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Solo esta ejecución</span>
            </div>
            <CredentialsForm value={credentials} onChange={setCredentials} surface="tertiary" />
          </section>

          <section
            onDragEnter={(event) => { event.preventDefault(); setDragging(true); }}
            onDragOver={(event) => event.preventDefault()}
            onDragLeave={(event) => { if (event.currentTarget === event.target) setDragging(false); }}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              chooseFile(event.dataTransfer.files[0] ?? null);
            }}
            className={`rounded-xl border border-dashed p-6 text-center transition-all ${dragging ? 'border-[var(--color-accent)] bg-[var(--color-accent)]/7' : file ? 'border-[var(--color-accent)]/30 bg-[var(--color-accent)]/4' : 'border-[var(--color-border)] bg-[var(--color-bg-secondary)]'}`}
          >
            <div className={`mx-auto grid h-12 w-12 place-items-center rounded-xl border ${file ? 'border-[var(--color-accent)]/25 bg-[var(--color-accent)]/8 text-[var(--color-accent)]' : 'border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 text-[var(--color-text-muted)]'}`}>
              {file ? <Icon name="check" className="h-5 w-5" /> : <Icon name="upload" className="h-5 w-5" />}
            </div>
            <p className="mt-4 text-sm font-medium">{file ? file.name : 'Arrastra aquí el guion Excel'}</p>
            <p className="mt-1 text-xs text-[var(--color-text-muted)]">Solo archivos .xlsx · el archivo se elimina después del análisis</p>
            <label className="mt-4 inline-flex cursor-pointer rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/55 px-4 py-2 text-xs font-mono text-[var(--color-text-secondary)] transition-colors hover:border-[var(--color-accent)]/35 hover:text-[var(--color-accent)]">
              {file ? 'CAMBIAR ARCHIVO' : 'SELECCIONAR ARCHIVO'}
              <input type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" onChange={(event) => chooseFile(event.target.files?.[0] ?? null)} className="sr-only" />
            </label>
          </section>

          <button
            type="button"
            onClick={loadExcel}
            disabled={!file || previewing || running}
            className="w-full rounded-lg border border-[var(--color-info)]/25 bg-[var(--color-info)]/8 px-4 py-3 text-xs font-mono font-bold text-[var(--color-info)] transition-all hover:border-[var(--color-info)]/50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {previewing ? 'ANALIZANDO...' : cases.length > 0 ? 'VOLVER A ANALIZAR' : 'ANALIZAR Y CREAR PLAN'}
          </button>

          {statusMessage && (
            <div role={isError ? 'alert' : 'status'} className={`rounded-lg border px-4 py-3 text-xs font-mono ${isError ? 'border-[var(--color-danger)]/30 bg-[var(--color-danger)]/6 text-[var(--color-danger)]' : 'border-[var(--color-accent)]/20 bg-[var(--color-accent)]/5 text-[var(--color-accent)]'}`}>
              {statusMessage}
            </div>
          )}
        </div>

        <div className="space-y-4">
          {automationPlan.length === 0 ? (
            <section className="grid min-h-[28rem] place-items-center rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/60 p-8 text-center">
              <div>
                <div className="mx-auto grid h-14 w-14 place-items-center rounded-full border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 font-mono text-lg text-[var(--color-text-muted)]">02</div>
                <h3 className="mt-4 text-sm font-semibold">El plan aparecerá aquí</h3>
                <p className="mx-auto mt-2 max-w-sm text-xs leading-relaxed text-[var(--color-text-muted)]">Selecciona un Excel y analízalo para revisar qué módulos pueden automatizarse antes de ejecutar.</p>
              </div>
            </section>
          ) : (
            <section className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]">
              <div className="flex flex-col gap-3 border-b border-[var(--color-border)] px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="text-sm font-semibold">2. Plan de ejecución</h3>
                  <p className="mt-1 text-[11px] text-[var(--color-text-muted)]">{automationPlan.length} módulos únicos · {cases.length} casos detectados · {pendingCount} pendientes</p>
                </div>
                <button type="button" onClick={toggleAll} disabled={running} className="text-left font-mono text-[10px] text-[var(--color-info)] hover:underline disabled:cursor-not-allowed disabled:opacity-40 sm:text-right">
                  {selectedModules.size === automationPlan.length ? 'DESELECCIONAR TODO' : 'SELECCIONAR TODO'}
                </button>
              </div>

              <div className="max-h-[30rem] divide-y divide-[var(--color-border)] overflow-y-auto">
                {automationPlan.map((item, index) => {
                  const isSelected = selectedModules.has(item.moduleCode);
                  return (
                    <label key={item.moduleCode} className={`flex cursor-pointer items-start gap-4 px-5 py-4 transition-colors ${isSelected ? 'bg-[var(--color-accent)]/4' : 'hover:bg-[var(--color-bg-hover)]/50'}`}>
                      <input
                        type="checkbox"
                        aria-label={`Incluir ${item.moduleCode}`}
                        checked={isSelected}
                        disabled={running}
                        onChange={() => toggleModule(item.moduleCode)}
                        className="mt-1 h-4 w-4 accent-[var(--color-accent)]"
                      />
                      <span className="grid h-8 w-8 flex-none place-items-center rounded-md border border-[var(--color-border)] bg-[var(--color-bg-primary)]/55 font-mono text-[10px] text-[var(--color-text-muted)]">{String(index + 1).padStart(2, '0')}</span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-center gap-2">
                          <span className="rounded bg-[var(--color-accent)]/10 px-2 py-0.5 font-mono text-[11px] font-bold text-[var(--color-accent)]">{item.moduleCode}</span>
                          <span className="text-[10px] text-[var(--color-text-muted)]">{item.cases.length} caso{item.cases.length === 1 ? '' : 's'} del Excel</span>
                        </span>
                        <span className="mt-2 block truncate text-xs text-[var(--color-text-secondary)]">{item.cases.map((testCase) => humanizeLabel(testCase.name)).join(' · ')}</span>
                      </span>
                    </label>
                  );
                })}
              </div>

              <div className="border-t border-[var(--color-border)] bg-[var(--color-bg-primary)]/25 p-4">
                <button
                  type="button"
                  onClick={runSelected}
                  disabled={selectedModules.size === 0 || running}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-[var(--color-accent)] px-4 py-3.5 text-sm font-mono font-bold text-[var(--color-bg-primary)] transition-all hover:bg-[#20f2b4] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {running ? 'EJECUTANDO PLAN...' : `EJECUTAR SELECCIÓN (${selectedModules.size})`}
                  {!running && <Icon name="arrow" className="h-4 w-4" />}
                </button>
                {running && (
                  <button
                    type="button"
                    onClick={cancelPlan}
                    className="mt-3 w-full rounded-lg border border-[var(--color-danger)]/35 bg-[var(--color-danger)]/6 px-4 py-3 text-xs font-mono font-bold text-[var(--color-danger)] transition-colors hover:bg-[var(--color-danger)]/10"
                  >
                    CANCELAR PLAN
                  </button>
                )}
              </div>
            </section>
          )}

          {executionPlan.length > 0 && (
            <section className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]">
              <div className="flex items-center justify-between border-b border-[var(--color-border)] px-5 py-4">
                <div>
                  <h3 className="text-sm font-semibold">Progreso del plan</h3>
                  <p className="mt-1 text-[11px] text-[var(--color-text-muted)]" aria-live="polite">
                    {executionPlan.filter((item) => item.state === 'COMPLETED').length} de {executionPlan.length} completados
                  </p>
                </div>
                <Link to="/history" className="text-[10px] font-mono text-[var(--color-info)] hover:underline">ABRIR HISTORIAL →</Link>
              </div>
              <div className="divide-y divide-[var(--color-border)]">
                {executionPlan.map((item, index) => (
                  <div key={item.moduleCode} className="flex items-center gap-3 px-5 py-3 text-sm">
                    <span className="grid h-7 w-7 place-items-center rounded border border-[var(--color-border)] font-mono text-[9px] text-[var(--color-text-muted)]">{String(index + 1).padStart(2, '0')}</span>
                    <div className="min-w-0 flex-1">
                      <span className="font-mono text-xs text-[var(--color-text-primary)]">{item.moduleCode}</span>
                      {item.error && <p className="mt-1 truncate text-[10px] text-[var(--color-danger)]" title={item.error}>{item.error}</p>}
                    </div>
                    <span className={`rounded-full px-2 py-0.5 font-mono text-[9px] ${planStateClass(item)}`}>
                      {item.result?.status || PLAN_STATE_LABELS[item.state]}
                    </span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
