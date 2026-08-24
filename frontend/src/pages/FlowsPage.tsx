import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CredentialsForm } from '../components/execution/CredentialsForm';
import { DEFAULT_CREDENTIALS, executionCredentialsError } from '../components/execution/executionForm';
import { LoadingState, PageState } from '../components/ui/PageState';
import { api, getErrorMessage } from '../services/api';
import { pollExecutionJob } from '../services/executionJobs';
import type { Credentials, FlowInfo, ParsedStep } from '../types';
import { executionOutcome } from '../utils/executionStatus';

interface StepState {
  code: string;
  name: string;
  implemented: boolean;
  required_data: string;
  status: 'idle' | 'running' | 'done' | 'error' | 'skipped';
  result?: string;
}

interface RunTotals {
  completed: number;
  failed: number;
  skipped: number;
}

const EMPTY_RUN_TOTALS: RunTotals = { completed: 0, failed: 0, skipped: 0 };
const MAX_FLOW_REPETITIONS = 99;

function normalizeRepeatCount(value: string): number {
  const parsedValue = Number.parseInt(value, 10);
  if (!Number.isFinite(parsedValue)) return 1;
  return Math.min(MAX_FLOW_REPETITIONS, Math.max(1, parsedValue));
}

function FlowsContent({ flowId }: { flowId?: string }) {
  const navigate = useNavigate();
  const [flows, setFlows] = useState<FlowInfo[]>([]);
  const [selectedFlow, setSelectedFlow] = useState<FlowInfo | null>(null);
  const [steps, setSteps] = useState<StepState[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [credentials, setCredentials] = useState<Credentials>(DEFAULT_CREDENTIALS);
  const [testCards, setTestCards] = useState('');
  const [testAccounts, setTestAccounts] = useState('');
  const [testClients, setTestClients] = useState('');
  const [repeatCount, setRepeatCount] = useState(1);
  const [isRunning, setIsRunning] = useState(false);
  const [currentStepIndex, setCurrentStepIndex] = useState(-1);
  const [currentRepeat, setCurrentRepeat] = useState(0);
  const [runTotals, setRunTotals] = useState<RunTotals>(EMPTY_RUN_TOTALS);
  const [plannedExecutions, setPlannedExecutions] = useState(0);
  const [stopRequested, setStopRequested] = useState(false);
  const [log, setLog] = useState<string[]>([]);
  const [uploadingData, setUploadingData] = useState(false);
  const [parsingSteps, setParsingSteps] = useState(false);
  const [parsedSteps, setParsedSteps] = useState<ParsedStep[]>([]);
  const [stepDescription, setStepDescription] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const stopRequestedRef = useRef(false);
  const activeJobIdRef = useRef<string | null>(null);

  useEffect(() => {
    let active = true;

    Promise.all([api.flows.list(), api.modules.list()])
      .then(([flowList, moduleList]) => {
        if (!active) return;
        setFlows(flowList);
        if (!flowId) return;

        const flow = flowList.find((item) => item.id === flowId);
        if (!flow) throw new Error(`Flujo ${flowId} no encontrado`);
        setSelectedFlow(flow);
        setSteps(
          flow.steps.map((step) => {
            const module = moduleList.find((item) => item.code === step.code);
            return {
              code: step.code,
              name: step.name,
              implemented: module?.implemented ?? false,
              required_data: module?.required_data || 'none',
              status: 'idle' as const,
            };
          }),
        );
      })
      .catch((error: unknown) => {
        if (active) setLoadError(getErrorMessage(error));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [flowId]);

  const handleTestDataUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingData(true);
    try {
      const data = await api.testData.parse(file);
      if (data.cards?.length) setTestCards(data.cards.join(', '));
      if (data.accounts?.length) setTestAccounts(data.accounts.map((a: string) => `${a}:AH`).join(', '));
      if (data.clients?.length) setTestClients(data.clients.join(', '));
      setLog((prev) => [...prev, `[OK] Datos cargados: ${data.cards?.length || 0} tarjetas, ${data.accounts?.length || 0} cuentas, ${data.clients?.length || 0} cedulas`]);
    } catch (error: unknown) {
      setLog((prev) => [...prev, `[ERROR] ${getErrorMessage(error)}`]);
    } finally {
      setUploadingData(false);
    }
  };

  const handleParseSteps = async () => {
    if (!stepDescription.trim() || !selectedFlow) return;
    setParsingSteps(true);
    try {
      const firstModule = selectedFlow.steps[0]?.code || '';
      const result = await api.steps.parse({ description: stepDescription, module_code: firstModule });
      setParsedSteps(result.steps || []);
      setLog((prev) => [...prev, `[OK] Pasos parseados: ${result.steps?.length || 0} acciones detectadas`]);
    } catch (error: unknown) {
      setLog((prev) => [...prev, `[ERROR] Parseo: ${getErrorMessage(error)}`]);
    } finally {
      setParsingSteps(false);
    }
  };

  const handleExecuteParsedSteps = async () => {
    if (!parsedSteps.length || !selectedFlow) return;
    const credentialError = executionCredentialsError(credentials);
    if (credentialError) {
      setLog((prev) => [...prev, `[ERROR] ${credentialError}`]);
      return;
    }
    setIsRunning(true);
    const firstModule = selectedFlow.steps[0]?.code || '';
    setLog((prev) => [...prev, `[INFO] Ejecutando ${parsedSteps.length} pasos parseados para ${firstModule}...`]);
    try {
      const result = await api.steps.execute({
        steps: parsedSteps,
        module_code: firstModule,
        credentials,
        test_data: { cards: testCards, accounts: testAccounts, clients: testClients },
      });
      if (result.results) {
        result.results.forEach((r) => {
          const statusIcon = r.status === 'ok' ? 'OK' : 'FAIL';
          setLog((prev) => [...prev, `  [${statusIcon}] Step ${r.step}: ${r.action} ${r.selector || r.target || ''} — ${r.error || r.reason || ''}`]);
        });
      }
      setLog((prev) => [...prev, `=== Fin ejecucion pasos: ${result.status} ===`]);
    } catch (error: unknown) {
      setLog((prev) => [...prev, `[ERROR] Ejecucion pasos: ${getErrorMessage(error)}`]);
    } finally {
      setIsRunning(false);
    }
  };

  const registerOutcome = (outcome: StepState['status']) => {
    setRunTotals((current) => ({
      completed: current.completed + (outcome === 'done' ? 1 : 0),
      failed: current.failed + (outcome === 'error' ? 1 : 0),
      skipped: current.skipped + (outcome === 'skipped' ? 1 : 0),
    }));
  };

  const executeStep = async (stepIndex: number, repeatIndex = currentRepeat): Promise<StepState['status']> => {
    const step = steps[stepIndex];
    if (!step.implemented) return 'idle';

    setCurrentStepIndex(stepIndex);
    setSteps((prev) => prev.map((s, i) => (i === stepIndex ? { ...s, status: 'running' } : s)));
    setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${repeatIndex + 1}] ${step.code} - ${step.name}`]);

    try {
      const createdJob = await api.executions.start({
        module_code: step.code,
        credentials,
        test_cards: testCards,
        test_accounts: testAccounts,
        test_clients: testClients,
      });
      activeJobIdRef.current = createdJob.job_id;
      if (stopRequestedRef.current) {
        await api.executions.cancel(createdJob.job_id);
      }
      const completedJob = await pollExecutionJob(createdJob.job_id, {
        initialJob: createdJob,
        retryErrors: false,
      });
      const result = completedJob?.result;
      if (!result) {
        throw new Error(completedJob?.error || 'La ejecución terminó sin resultado');
      }
      const resultOutcome = executionOutcome(result.status);
      const outcome: StepState['status'] = resultOutcome === 'success'
        ? 'done'
        : resultOutcome === 'warning'
          ? 'skipped'
          : 'error';
      setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${repeatIndex + 1}] ${step.code}: ${result.status}`]);
      setSteps((prev) =>
        prev.map((s, i) =>
          i === stepIndex
            ? { ...s, status: outcome, result: result.status }
            : s
        )
      );
      registerOutcome(outcome);
      return outcome;
    } catch (error: unknown) {
      const message = getErrorMessage(error);
      setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${repeatIndex + 1}] ${step.code}: ERROR - ${message}`]);
      setSteps((prev) =>
        prev.map((s, i) => (i === stepIndex ? { ...s, status: 'error', result: message } : s))
      );
      registerOutcome('error');
      return 'error';
    } finally {
      activeJobIdRef.current = null;
    }
  };

  const executeSingleStep = async (stepIndex: number) => {
    const credentialError = executionCredentialsError(credentials);
    if (credentialError) {
      setLog((prev) => [...prev, `[ERROR] ${credentialError}`]);
      return;
    }
    setIsRunning(true);
    setRunTotals(EMPTY_RUN_TOTALS);
    setPlannedExecutions(1);
    setStopRequested(false);
    stopRequestedRef.current = false;
    try {
      await executeStep(stepIndex, 0);
    } finally {
      setIsRunning(false);
      setCurrentStepIndex(-1);
    }
  };

  const requestStop = async () => {
    stopRequestedRef.current = true;
    setStopRequested(true);
    setLog((current) => [...current, '[INFO] Detención solicitada; cancelando el paso activo.']);
    const activeJobId = activeJobIdRef.current;
    if (!activeJobId) return;
    try {
      await api.executions.cancel(activeJobId);
    } catch (error: unknown) {
      setLog((current) => [...current, `[ERROR] No se pudo cancelar: ${getErrorMessage(error)}`]);
    }
  };

  const executeAll = async () => {
    const credentialError = executionCredentialsError(credentials);
    if (credentialError) {
      setLog((prev) => [...prev, `[ERROR] ${credentialError}`]);
      return;
    }
    setIsRunning(true);
    setLog([]);
    setRunTotals(EMPTY_RUN_TOTALS);
    setStopRequested(false);
    stopRequestedRef.current = false;
    const impl = steps.filter((s) => s.implemented);
    setPlannedExecutions(impl.length * repeatCount);
    setLog((prev) => [...prev, `=== Iniciando ${impl.length} pasos x ${repeatCount} repeticiones ===`]);

    try {
      executionLoop: for (let repeatIndex = 0; repeatIndex < repeatCount; repeatIndex++) {
        if (stopRequestedRef.current) break;
        setCurrentRepeat(repeatIndex);
        setLog((prev) => [...prev, `--- Repetición ${repeatIndex + 1}/${repeatCount} ---`]);
        setSteps((prev) => prev.map((step) => ({ ...step, status: 'idle' })));
        for (let stepIndex = 0; stepIndex < steps.length; stepIndex++) {
          if (stopRequestedRef.current) break executionLoop;
          if (steps[stepIndex].implemented) {
            await executeStep(stepIndex, repeatIndex);
          }
        }
      }
      const wasStopped = stopRequestedRef.current;
      setLog((prev) => [
        ...prev,
        wasStopped
          ? '=== Ejecución detenida por el usuario ==='
          : `=== Ejecución completada: ${repeatCount} repeticiones ===`,
      ]);
    } finally {
      setIsRunning(false);
      setCurrentStepIndex(-1);
      setCurrentRepeat(0);
      setStopRequested(false);
      stopRequestedRef.current = false;
    }
  };

  const totalImplemented = steps.filter((s) => s.implemented).length;
  const processedExecutions = runTotals.completed + runTotals.failed + runTotals.skipped;
  const totalExecutions = plannedExecutions || totalImplemented * repeatCount;
  const progress = totalExecutions > 0
    ? Math.min(100, Math.round((processedExecutions / totalExecutions) * 100))
    : 0;

  const needsCards = steps.some((s) => s.required_data === 'cards');
  const needsAccounts = steps.some((s) => s.required_data === 'accounts');
  const needsClients = steps.some((s) => s.required_data === 'clients');
  const needsParams = steps.some((s) => s.required_data === 'params');
  const dataFieldCount = [needsCards, needsAccounts, needsClients, needsParams].filter(Boolean).length;

  if (loading) {
    return <LoadingState label={flowId ? 'Cargando flujo...' : 'Cargando procesos...'} />;
  }

  if (loadError || (flowId && !selectedFlow)) {
    return (
      <PageState
        title="No se pudo cargar el flujo"
        detail={loadError || `Flujo ${flowId} no encontrado`}
        tone="danger"
        actionLabel="VOLVER A PROCESOS"
        onAction={() => navigate('/flows')}
      />
    );
  }

  if (!flowId) {
    return (
      <div className="space-y-8">
        <header>
          <h2 className="text-2xl font-bold">Procesos de Negocio</h2>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            Selecciona un flujo para ejecutar sus pasos secuencialmente
          </p>
        </header>
        {flows.length === 0 ? (
          <PageState title="No hay procesos configurados" />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {flows.map((flow) => (
            <button
              key={flow.id}
              onClick={() => navigate(`/flows/${flow.id}`)}
              className="text-left bg-[var(--color-bg-secondary)] border border-[var(--color-border)] hover:border-[var(--color-accent-dim)] rounded-lg p-5 transition-all"
            >
              <h4 className="text-sm font-semibold">{flow.name}</h4>
              <p className="text-xs text-[var(--color-text-secondary)] mt-1">{flow.description}</p>
              <div className="mt-2 flex flex-wrap gap-1">
                {flow.steps.map((s) => (
                  <span key={s.code} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] font-mono">
                    {s.code}
                  </span>
                ))}
              </div>
            </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <button onClick={() => navigate('/flows')} className="text-xs text-[var(--color-text-muted)] hover:text-[var(--color-accent)] transition-colors mb-1">
            ← Volver a procesos
          </button>
          <h2 className="text-2xl font-bold">{selectedFlow!.name}</h2>
          <p className="text-sm text-[var(--color-text-secondary)]">{selectedFlow!.description}</p>
        </div>
        <div className="flex w-full flex-col gap-3 sm:flex-row sm:items-center lg:w-auto">
          <div className="flex items-center gap-2">
            <label className="text-[10px] text-[var(--color-text-muted)] font-mono uppercase">Repetir</label>
            <input
              type="number"
              min={1}
              max={MAX_FLOW_REPETITIONS}
              value={repeatCount}
              onChange={(e) => setRepeatCount(normalizeRepeatCount(e.target.value))}
              disabled={isRunning}
              className="w-14 bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-2 py-1.5 text-xs text-[var(--color-text-primary)] font-mono text-center"
            />
            <span className="text-[10px] text-[var(--color-text-muted)] font-mono">vez/veces</span>
          </div>
          <button
            type="button"
            data-testid="run-flow"
            onClick={isRunning ? requestStop : executeAll}
            disabled={totalImplemented === 0 || stopRequested}
            className={`w-full px-6 py-3 font-mono text-sm font-bold rounded-md transition-all sm:w-auto ${
              stopRequested || totalImplemented === 0
                ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] cursor-not-allowed'
                : isRunning
                ? 'border border-[var(--color-danger)]/40 bg-[var(--color-danger)]/10 text-[var(--color-danger)] hover:bg-[var(--color-danger)]/15'
                : 'bg-[var(--color-accent)] text-[var(--color-bg-primary)] hover:bg-[var(--color-accent-dim)] hover:shadow-[0_0_20px_rgba(0,229,160,0.2)]'
            }`}
          >
            {stopRequested ? 'DETENIENDO...' : isRunning ? 'DETENER AHORA' : 'EJECUTAR TODO'}
          </button>
        </div>
      </header>

      {isRunning && (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-info)]/30 rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--color-info)]">
              Repetición {currentRepeat + 1}/{repeatCount} · Ejecución {Math.min(processedExecutions + 1, totalExecutions)}/{totalExecutions}: {steps[currentStepIndex]?.code}
            </span>
            <span className="text-[var(--color-text-secondary)]">{progress}%</span>
          </div>
          <div className="h-1.5 bg-[var(--color-bg-tertiary)] rounded-full overflow-hidden">
            <div className="h-full bg-[var(--color-info)] rounded-full transition-all duration-500 animate-pulse" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      {processedExecutions > 0 && !isRunning && (
        <div className={`text-sm font-mono p-3 rounded-md flex items-center gap-3 ${
          runTotals.failed > 0 ? 'bg-[var(--color-warning)]/10 text-[var(--color-warning)] border border-[var(--color-warning)]/30' :
          'bg-[var(--color-accent)]/10 text-[var(--color-accent)] border border-[var(--color-accent)]/30'
        }`}>
          <span className="text-lg">{runTotals.failed > 0 ? '⚠' : '✓'}</span>
          <span>Procesadas: {processedExecutions} · {runTotals.completed} OK · {runTotals.failed} fallos · {runTotals.skipped} omitidas</span>
        </div>
      )}

      <div className="rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5">
        <CredentialsForm
          value={credentials}
          onChange={setCredentials}
          surface="tertiary"
          className="grid-cols-1 sm:grid-cols-2 xl:grid-cols-4"
        />
      </div>

      {dataFieldCount > 0 && (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5 space-y-3">
          <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2">
              <span className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider font-mono">Datos de prueba</span>
              <span className="text-[10px] text-[var(--color-text-muted)]">(segun lo que requiera el flujo)</span>
            </div>
            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".xlsx"
                onChange={handleTestDataUpload}
                className="hidden"
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingData}
                className="text-[10px] font-mono px-3 py-1.5 rounded border border-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-accent)] hover:border-[var(--color-accent-dim)] transition-all disabled:opacity-50"
              >
                {uploadingData ? 'CARGANDO...' : '📂 SUBIR EXCEL DE DATOS'}
              </button>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {needsCards && (
              <div>
                <label className="text-[10px] text-[var(--color-text-muted)] font-mono mb-1 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-danger)]" />
                  Tarjetas (obligatorio)
                </label>
                <textarea className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-xs text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono h-16 resize-none" placeholder="4232163170206518, 4232162290117332" value={testCards} onChange={(e) => setTestCards(e.target.value)} />
              </div>
            )}
            {needsAccounts && (
              <div>
                <label className="text-[10px] text-[var(--color-text-muted)] font-mono mb-1 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-danger)]" />
                  Cuentas (obligatorio)
                </label>
                <textarea className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-xs text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono h-16 resize-none" placeholder="010102004625:AH, 011002002873:CC" value={testAccounts} onChange={(e) => setTestAccounts(e.target.value)} />
              </div>
            )}
            {needsClients && (
              <div>
                <label className="text-[10px] text-[var(--color-text-muted)] font-mono mb-1 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-danger)]" />
                  Cedulas / IDs (obligatorio)
                </label>
                <textarea className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-xs text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono h-16 resize-none" placeholder="0301888046, 0301295663" value={testClients} onChange={(e) => setTestClients(e.target.value)} />
              </div>
            )}
            {needsParams && (
              <div className="col-span-full rounded border border-[var(--color-border)] bg-[var(--color-bg-tertiary)] px-3 py-2 text-xs text-[var(--color-text-muted)]">
                Los modulos con parametros usan su fixture CSV configurado. Para reemplazarlo, carga el archivo desde la pantalla del modulo.
              </div>
            )}
          </div>
        </div>
      )}

      {dataFieldCount === 0 && (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-4 text-center">
          <span className="text-xs text-[var(--color-text-muted)] font-mono">Este flujo no requiere datos de prueba adicionales</span>
        </div>
      )}

      <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-accent-dim)]/30 rounded-lg p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider font-mono">Parseo Inteligente de Pasos</span>
            <span className="text-[10px] text-[var(--color-text-muted)]">(pega la descripcion del Excel)</span>
          </div>
        </div>
        <textarea
          className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-xs text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono h-20 resize-none"
          placeholder={`Ejemplo:\n1. Ingresar al modulo CM14\n2. Ingresar la tarjeta 4232160000000001\n3. Hacer clic en Buscar\n4. Hacer clic en Imprimir\n5. Validar que muestre la trazabilidad`}
          value={stepDescription}
          onChange={(e) => setStepDescription(e.target.value)}
        />
        <div className="flex gap-2">
          <button
            onClick={handleParseSteps}
            disabled={parsingSteps || !stepDescription.trim()}
            className={`px-4 py-2 text-xs font-mono font-bold rounded transition-all ${
              parsingSteps ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] cursor-not-allowed' :
              'bg-[var(--color-accent)]/20 text-[var(--color-accent)] border border-[var(--color-accent-dim)] hover:bg-[var(--color-accent)]/30'
            }`}
          >
            {parsingSteps ? 'PARSEANDO...' : '⚡ PARSEAR PASOS'}
          </button>
          {parsedSteps.length > 0 && (
            <button
              onClick={handleExecuteParsedSteps}
              disabled={isRunning}
              className={`px-4 py-2 text-xs font-mono font-bold rounded transition-all ${
                isRunning ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] cursor-not-allowed' :
                'bg-[var(--color-accent)] text-[var(--color-bg-primary)] hover:bg-[var(--color-accent-dim)]'
              }`}
            >
              ▶ EJECUTAR {parsedSteps.length} PASOS
            </button>
          )}
        </div>
        {parsedSteps.length > 0 && (
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {parsedSteps.map((s, i) => (
              <div key={i} className="flex items-center gap-2 text-xs font-mono bg-[var(--color-bg-tertiary)]/50 px-3 py-1.5 rounded">
                <span className="text-[10px] text-[var(--color-text-muted)] w-6">{i + 1}.</span>
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                  s.action === 'click' ? 'bg-blue-500/20 text-blue-400' :
                  s.action === 'fill' ? 'bg-amber-500/20 text-amber-400' :
                  s.action === 'navigate' ? 'bg-purple-500/20 text-purple-400' :
                  s.action === 'assert' ? 'bg-green-500/20 text-green-400' :
                  s.action === 'wait' ? 'bg-gray-500/20 text-gray-400' :
                  'bg-cyan-500/20 text-cyan-400'
                }`}>{s.action}</span>
                <span className="text-[var(--color-text-secondary)] truncate flex-1">{s.selector || s.target || s.description}</span>
                {s.value && <span className="text-[var(--color-accent)]">{s.value}</span>}
                {s.retry_on_blur && <span className="text-[10px] text-amber-400">↻retry</span>}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-3">
        {steps.map((step, i) => (
          <div
            key={step.code}
            className={`flex flex-col gap-4 bg-[var(--color-bg-secondary)] border rounded-lg p-4 transition-all duration-200 sm:flex-row sm:items-center sm:justify-between ${
              step.status === 'running'
                ? 'border-[var(--color-info)] shadow-[0_0_15px_rgba(88,166,255,0.2)] scale-[1.01]'
                : step.status === 'done'
                ? 'border-[var(--color-accent-dim)]'
                : step.status === 'skipped'
                ? 'border-[var(--color-warning)]'
                : step.status === 'error'
                ? 'border-[var(--color-danger)]'
                : 'border-[var(--color-border)]'
            } ${!step.implemented ? 'opacity-50' : ''}`}
          >
            <div className="flex items-center gap-4">
              <span className={`text-lg font-mono w-9 h-9 flex items-center justify-center rounded-full border transition-all ${
                step.status === 'done' ? 'text-[var(--color-accent)] border-[var(--color-accent)] bg-[var(--color-accent)]/10' :
                step.status === 'skipped' ? 'text-[var(--color-warning)] border-[var(--color-warning)] bg-[var(--color-warning)]/10' :
                step.status === 'error' ? 'text-[var(--color-danger)] border-[var(--color-danger)] bg-[var(--color-danger)]/10' :
                step.status === 'running' ? 'text-[var(--color-info)] border-[var(--color-info)] bg-[var(--color-info)]/10 animate-pulse' :
                'text-[var(--color-text-muted)] border-[var(--color-border)]'
              }`}>
                {step.status === 'done' ? '✓' : step.status === 'error' ? '✗' : step.status === 'skipped' ? '⊘' : step.status === 'running' ? '◉' : i + 1}
              </span>
              <div>
                <div className="flex items-center gap-2">
                  <span className={`text-xs font-mono px-1.5 py-0.5 rounded ${step.implemented ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]' : 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'}`}>{step.code}</span>
                  <span className="text-sm font-medium">{step.name}</span>
                </div>
                {step.status === 'running' && <span className="text-xs text-[var(--color-info)] font-mono animate-pulse mt-0.5 block">Ejecutando pytest...</span>}
                {step.result && step.status !== 'running' && (
                  <span className={`text-xs font-mono mt-0.5 block ${step.status === 'done' ? 'text-[var(--color-accent)]' : 'text-[var(--color-danger)]'}`}>{step.result}</span>
                )}
              </div>
            </div>
            <div className="flex w-full items-center justify-end gap-3 sm:w-auto">
              {!step.implemented && <span className="text-[10px] text-[var(--color-warning)] bg-[#3d2e00] px-2 py-0.5 rounded font-mono">PENDIENTE</span>}
              {step.status === 'done' && <span className="text-[10px] text-[var(--color-accent)] bg-[var(--color-accent)]/10 px-2 py-0.5 rounded font-mono">EXITO</span>}
              <button
                type="button"
                aria-label={`Ejecutar ${step.code}`}
                onClick={() => executeSingleStep(i)}
                disabled={!step.implemented || isRunning}
                className={`px-4 py-1.5 text-xs font-mono font-bold rounded transition-all ${
                  step.implemented && !isRunning
                    ? 'bg-[var(--color-accent)] text-[var(--color-bg-primary)] hover:bg-[var(--color-accent-dim)]'
                    : 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] cursor-not-allowed'
                }`}
              >
                {step.status === 'running' ? '...' : step.status === 'done' ? 'REPETIR' : 'EJECUTAR'}
              </button>
            </div>
          </div>
        ))}
      </div>

      {log.length > 0 && (
        <div className="bg-[#0d1117] border border-[var(--color-border)] rounded-lg overflow-hidden">
          <div className="flex items-center justify-between px-4 py-2 border-b border-[var(--color-border)] bg-[var(--color-bg-tertiary)]">
            <span className="text-xs font-mono text-[var(--color-text-muted)]">LOG DE EJECUCION</span>
            <button onClick={() => setLog([])} className="text-[10px] text-[var(--color-text-muted)] hover:text-[var(--color-danger)] font-mono">LIMPIAR</button>
          </div>
          <div className="p-4 max-h-64 overflow-y-auto font-mono text-xs space-y-1 text-[var(--color-text-secondary)]">
            {log.map((line, i) => (
              <div key={i} className={`${
                line.includes('ERROR') ? 'text-[var(--color-danger)]' :
                line.includes('COMPLETO') ? 'text-[var(--color-accent)]' :
                line.includes('===') || line.includes('---') ? 'text-[var(--color-info)]' : ''
              }`}>{line}</div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function FlowsPage() {
  const { flowId } = useParams<{ flowId?: string }>();
  return <FlowsContent key={flowId || 'catalog'} flowId={flowId} />;
}
