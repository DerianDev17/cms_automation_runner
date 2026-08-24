import { useEffect, useMemo, useState } from 'react';
import { CredentialsForm } from '../components/execution/CredentialsForm';
import {
  DEFAULT_CREDENTIALS,
  EXECUTION_INPUT_CLASS,
  executionCredentialsError,
} from '../components/execution/executionForm';
import { Icon } from '../components/ui/Icon';
import { api, getErrorMessage } from '../services/api';
import type {
  AutomationLearningStats,
  AutomationPlanResponse,
  AutomationPlanStep,
  Credentials,
  ModuleInfo,
  StepExecutionResponse,
} from '../types';

const SOURCE_LABELS = {
  deterministic: 'Regla segura',
  catalog: 'Catálogo',
  semantic: 'Objetivo visible',
  learned: 'Aprendido',
  manual: 'Paso manual',
  unknown: 'Revisión',
} as const;

const EMPTY_STATS: AutomationLearningStats = {
  total_rules: 0,
  active_rules: 0,
  approvals: 0,
  rejections: 0,
};

function stepIsReady(step: AutomationPlanStep): boolean {
  if (step.requires_review) return false;
  if (step.action === 'navigate' || step.action === 'wait' || step.action === 'capture') return true;
  if (step.action === 'manual') return false;
  if (!step.selector?.trim() && !step.target?.trim()) return false;
  if ((step.action === 'fill' || step.action === 'select') && !step.value?.trim()) return false;
  return true;
}

function confidenceTone(step: AutomationPlanStep): string {
  if (step.source === 'learned') return 'border-[var(--color-accent)]/30 bg-[var(--color-accent)]/8 text-[var(--color-accent)]';
  if (step.requires_review) return 'border-[var(--color-warning)]/35 bg-[var(--color-warning)]/8 text-[var(--color-warning)]';
  return 'border-[var(--color-info)]/30 bg-[var(--color-info)]/8 text-[var(--color-info)]';
}

export default function AutomationAssistantPage() {
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [moduleCode, setModuleCode] = useState('CM35');
  const [description, setDescription] = useState('');
  const [credentials, setCredentials] = useState<Credentials>(DEFAULT_CREDENTIALS);
  const [plan, setPlan] = useState<AutomationPlanResponse | null>(null);
  const [stats, setStats] = useState<AutomationLearningStats>(EMPTY_STATS);
  const [result, setResult] = useState<StepExecutionResponse | null>(null);
  const [busy, setBusy] = useState<'plan' | 'execute' | 'feedback' | null>(null);
  const [message, setMessage] = useState('Describe un caso manual para construir un plan verificable.');

  useEffect(() => {
    void Promise.all([api.modules.list(), api.assistant.stats()])
      .then(([moduleList, learningStats]) => {
        setModules(moduleList.filter((module) => module.implemented));
        setStats(learningStats);
      })
      .catch((error: unknown) => setMessage(`No se pudo iniciar el asistente: ${getErrorMessage(error)}`));
  }, []);

  const allStepsReady = useMemo(
    () => Boolean(plan?.steps.length) && (plan?.steps.every(stepIsReady) ?? false),
    [plan],
  );
  const credentialError = executionCredentialsError(credentials);
  const readyToExecute = allStepsReady && credentialError === null;

  const refreshStats = async () => setStats(await api.assistant.stats());

  const generatePlan = async () => {
    if (!description.trim()) {
      setMessage('Escribe primero los pasos o el resultado que deseas automatizar.');
      return;
    }
    setBusy('plan');
    setResult(null);
    try {
      const generated = await api.assistant.plan({ description, module_code: moduleCode });
      const previousSteps = new Map(plan?.steps.map((step) => [step.index, step]) ?? []);
      const preservedPlan = {
        ...generated,
        steps: generated.steps.map((step) => {
          const previous = previousSteps.get(step.index);
          return previous && previous.action === step.action && previous.description === step.description
            ? { ...step, value: previous.value, target: previous.target }
            : step;
        }),
      };
      setPlan(preservedPlan);
      setMessage(
        generated.ready_to_execute
          ? 'Plan listo. Revisa los pasos antes de ejecutar.'
          : `${generated.review_count} paso(s) necesitan objetivo, selector o dato de prueba.`,
      );
    } catch (error: unknown) {
      setMessage(`No se pudo generar el plan: ${getErrorMessage(error)}`);
    } finally {
      setBusy(null);
    }
  };

  const updateStep = (index: number, update: Partial<AutomationPlanStep>) => {
    setPlan((current) => current ? {
      ...current,
      steps: current.steps.map((step) => step.index === index ? { ...step, ...update } : step),
    } : current);
  };

  const submitFeedback = async (step: AutomationPlanStep, approved: boolean) => {
    if (!step.selector?.trim()) {
      setMessage('Escribe un selector antes de aprobar el aprendizaje.');
      return;
    }
    setBusy('feedback');
    try {
      const feedback = await api.assistant.feedback({
        module_code: moduleCode,
        description: step.description,
        action: step.action,
        selector: step.selector,
        approved,
        note: approved ? 'Aprobado desde la consola QA' : 'Rechazado desde la consola QA',
      });
      setMessage(feedback.message);
      await refreshStats();
      await generatePlan();
    } catch (error: unknown) {
      setMessage(`No se pudo guardar el aprendizaje: ${getErrorMessage(error)}`);
    } finally {
      setBusy(null);
    }
  };

  const executePlan = async () => {
    if (!plan || !allStepsReady) {
      setMessage('Completa todos los objetivos, selectores y valores antes de ejecutar.');
      return;
    }
    if (credentialError) {
      setMessage(credentialError);
      return;
    }
    setBusy('execute');
    setResult(null);
    try {
      const execution = await api.steps.execute({
        module_code: moduleCode,
        credentials,
        steps: plan.steps.map(({ action, selector, target, value, frame_name, retry_on_blur, wait_after_ms, description: stepDescription }) => ({
          action,
          selector,
          target,
          value,
          frame_name,
          retry_on_blur,
          wait_after_ms,
          description: stepDescription,
        })),
      });
      setResult(execution);
      setMessage(`Ejecución finalizada: ${execution.status}`);
    } catch (error: unknown) {
      setMessage(`No se pudo ejecutar el plan: ${getErrorMessage(error)}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-7 ui-rise-in">
      <header className="relative overflow-hidden rounded-2xl border border-[var(--color-accent)]/18 bg-[linear-gradient(120deg,rgba(18,31,38,0.98),rgba(10,17,23,0.96))] p-6 shadow-[0_24px_80px_rgba(0,0,0,0.24)] sm:p-8">
        <div className="absolute -right-16 -top-24 h-64 w-64 rounded-full border border-[var(--color-accent)]/10 shadow-[inset_0_0_70px_rgba(48,224,164,0.035)]" />
        <div className="relative grid gap-7 xl:grid-cols-[1fr_auto] xl:items-end">
          <div>
            <div className="mb-3 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.22em] text-[var(--color-accent)]">
              <Icon name="assistant" className="h-4 w-4" />
              Guardrail learning · aprobación humana
            </div>
            <h2 className="max-w-4xl text-3xl font-bold tracking-tight sm:text-4xl">Asistente de automatización</h2>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--color-text-secondary)]">
              Convierte casos manuales en pasos ejecutables. Aprende selectores confirmados y detiene cualquier validación que no pueda demostrar.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-px overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-border)]">
            {[
              ['REGLAS', stats.active_rules],
              ['APROBADAS', stats.approvals],
              ['RECHAZADAS', stats.rejections],
            ].map(([label, value]) => (
              <div key={label} className="min-w-24 bg-[var(--color-bg-primary)]/85 px-4 py-3 text-center">
                <p className="font-mono text-lg font-bold text-[var(--color-accent)]">{value}</p>
                <p className="mt-1 text-[8px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">{label}</p>
              </div>
            ))}
          </div>
        </div>
      </header>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.15fr)_minmax(22rem,0.85fr)]">
        <section className="space-y-5 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/92 p-5 sm:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-info)]">01 · Instrucción</p>
              <h3 className="mt-1 text-lg font-bold">Describe el comportamiento esperado</h3>
            </div>
            <select
              value={moduleCode}
              onChange={(event) => {
                setModuleCode(event.target.value);
                setPlan(null);
              }}
              className={`${EXECUTION_INPUT_CLASS} w-auto min-w-28`}
              aria-label="Módulo CMS"
            >
              {modules.length === 0 && <option value="CM35">CM35</option>}
              {modules.map((module) => <option key={module.code} value={module.code}>{module.code} · {module.name}</option>)}
            </select>
          </div>
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={8}
            className={`${EXECUTION_INPUT_CLASS} resize-y leading-6`}
            placeholder={`1. Ingresar al módulo ${moduleCode}\n2. Hacer clic en Buscar\n3. Validar que se muestre el resultado final`}
            aria-label="Descripción del caso de prueba"
          />
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-5 text-[var(--color-text-muted)]">No se aprende de una ejecución por sí sola. Solo de selectores que apruebes.</p>
            <button
              type="button"
              onClick={() => void generatePlan()}
              disabled={busy !== null}
              className="rounded-lg bg-[var(--color-accent)] px-5 py-3 font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-[var(--color-bg-primary)] transition hover:bg-[#20f2b4] disabled:cursor-not-allowed disabled:opacity-45"
            >
              {busy === 'plan' ? 'ANALIZANDO...' : 'GENERAR PLAN'}
            </button>
          </div>
        </section>

        <aside className="space-y-4 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/76 p-5 sm:p-6">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-warning)]">02 · Acceso controlado</p>
            <h3 className="mt-1 text-lg font-bold">Credenciales de esta ejecución</h3>
            <p className="mt-2 text-xs leading-5 text-[var(--color-text-muted)]">Se envían al proceso y nunca se incorporan a la memoria aprendida.</p>
          </div>
          <CredentialsForm value={credentials} onChange={setCredentials} className="grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2" surface="tertiary" />
        </aside>
      </div>

      <section className="overflow-hidden rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/88">
        <div className="flex flex-col gap-3 border-b border-[var(--color-border)] px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-accent)]">03 · Plan verificable</p>
            <p className="mt-1 text-sm text-[var(--color-text-secondary)]">{message}</p>
          </div>
          {plan && (
            <div className={`rounded-full border px-3 py-1 font-mono text-[9px] uppercase tracking-wider ${allStepsReady ? 'border-[var(--color-accent)]/30 text-[var(--color-accent)]' : 'border-[var(--color-warning)]/30 text-[var(--color-warning)]'}`}>
              {allStepsReady ? 'Listo para ejecutar' : `${plan.steps.filter((step) => !stepIsReady(step)).length} pendientes`}
            </div>
          )}
        </div>

        {!plan ? (
          <div className="grid min-h-52 place-items-center px-6 py-12 text-center">
            <div>
              <Icon name="assistant" className="mx-auto h-9 w-9 text-[var(--color-text-muted)] opacity-40" />
              <p className="mt-3 text-sm text-[var(--color-text-muted)]">El plan aparecerá aquí con su evidencia de confianza.</p>
            </div>
          </div>
        ) : (
          <div className="divide-y divide-[var(--color-border)]">
            {plan.steps.map((step) => (
              <article key={step.index} className="grid gap-4 px-5 py-5 sm:px-6 lg:grid-cols-[3rem_minmax(0,1fr)_auto] lg:items-start">
                <div className="grid h-10 w-10 place-items-center rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-primary)] font-mono text-xs font-bold text-[var(--color-text-muted)]">{String(step.index).padStart(2, '0')}</div>
                <div className="min-w-0 space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[10px] font-bold uppercase text-[var(--color-text-primary)]">{step.action}</span>
                    <span className={`rounded-full border px-2 py-0.5 font-mono text-[8px] uppercase tracking-wider ${confidenceTone(step)}`}>
                      {SOURCE_LABELS[step.source]} · {Math.round(step.confidence * 100)}%
                    </span>
                  </div>
                  <p className="text-sm leading-5 text-[var(--color-text-secondary)]">{step.description}</p>
                  <div className="grid gap-3 md:grid-cols-3">
                    <label className="space-y-1">
                      <span className="font-mono text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Selector</span>
                      <input
                        value={step.selector ?? ''}
                        onChange={(event) => {
                          const selector = event.target.value;
                          const usesSemanticTarget = !selector.trim() && Boolean(step.target?.trim());
                          const missingValue = (step.action === 'fill' || step.action === 'select') && !step.value?.trim();
                          updateStep(step.index, {
                            selector,
                            source: usesSemanticTarget ? 'semantic' : 'unknown',
                            confidence: usesSemanticTarget ? 0.72 : 0.1,
                            requires_review: usesSemanticTarget ? missingValue : true,
                            warning: usesSemanticTarget
                              ? (missingValue ? 'Define el valor o dato de prueba que utilizará este paso.' : undefined)
                              : 'Aprueba este selector antes de habilitar la ejecución.',
                          });
                        }}
                        className={EXECUTION_INPUT_CLASS}
                        placeholder="Ej. #resultado-final"
                      />
                    </label>
                    <label className="space-y-1">
                      <span className="font-mono text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Objetivo visible</span>
                      <input
                        value={step.target ?? ''}
                        onChange={(event) => {
                          const target = event.target.value;
                          const hasLocator = Boolean(step.selector?.trim() || target.trim());
                          const missingValue = (step.action === 'fill' || step.action === 'select') && !step.value?.trim();
                          updateStep(step.index, {
                            target,
                            source: step.selector?.trim() ? step.source : (target.trim() ? 'semantic' : 'unknown'),
                            confidence: step.selector?.trim() ? step.confidence : (target.trim() ? 0.72 : 0.1),
                            requires_review: !hasLocator || missingValue,
                            warning: !hasLocator
                              ? 'Define un objetivo visible o aprueba un selector verificable.'
                              : (missingValue ? 'Define el valor o dato de prueba que utilizará este paso.' : undefined),
                          });
                        }}
                        className={EXECUTION_INPUT_CLASS}
                        placeholder="Ej. Solicitar"
                      />
                    </label>
                    <label className="space-y-1">
                      <span className="font-mono text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Valor / dato</span>
                      <input
                        value={step.value ?? ''}
                        onChange={(event) => updateStep(step.index, { value: event.target.value })}
                        className={EXECUTION_INPUT_CLASS}
                        placeholder={step.action === 'wait' ? 'Milisegundos' : 'Opcional según acción'}
                      />
                    </label>
                  </div>
                  {!stepIsReady(step) && <p className="text-xs text-[var(--color-warning)]">{step.warning || 'Completa la información requerida.'}</p>}
                </div>
                <div className="flex gap-2 lg:flex-col">
                  {step.selector && !['navigate', 'wait'].includes(step.action) && (
                    <button
                      type="button"
                      onClick={() => void submitFeedback(step, true)}
                      disabled={busy !== null}
                      className="rounded-md border border-[var(--color-accent)]/25 px-3 py-2 font-mono text-[9px] text-[var(--color-accent)] transition hover:bg-[var(--color-accent)]/8 disabled:opacity-40"
                    >
                      APROBAR
                    </button>
                  )}
                  {step.source === 'learned' && (
                    <button
                      type="button"
                      onClick={() => void submitFeedback(step, false)}
                      disabled={busy !== null}
                      className="rounded-md border border-[var(--color-danger)]/25 px-3 py-2 font-mono text-[9px] text-[var(--color-danger)] transition hover:bg-[var(--color-danger)]/8 disabled:opacity-40"
                    >
                      RECHAZAR
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}

        {plan && (
          <div className="flex flex-col gap-3 border-t border-[var(--color-border)] bg-[var(--color-bg-primary)]/35 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <p className="text-xs text-[var(--color-text-muted)]">La ejecución abre Chromium y opera el ambiente indicado. Revisa el plan antes de continuar.</p>
            <button
              type="button"
              onClick={() => void executePlan()}
              disabled={!readyToExecute || busy !== null}
              className="flex items-center justify-center gap-2 rounded-lg border border-[var(--color-accent)]/30 bg-[var(--color-accent)]/10 px-5 py-3 font-mono text-[10px] font-bold text-[var(--color-accent)] transition hover:bg-[var(--color-accent)]/16 disabled:cursor-not-allowed disabled:border-[var(--color-border)] disabled:text-[var(--color-text-muted)]"
            >
              <Icon name="arrow" className="h-4 w-4" />
              {busy === 'execute'
                ? 'EJECUTANDO...'
                : !allStepsReady
                  ? 'REVISA EL PLAN'
                  : credentialError
                    ? 'COMPLETA EL ACCESO'
                    : 'EJECUTAR PLAN'}
            </button>
          </div>
        )}
      </section>

      {result && (
        <section className="rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)] p-5 sm:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--color-info)]">Resultado observado</p>
              <h3 className="mt-1 text-lg font-bold">{result.status}</h3>
            </div>
            <span className="font-mono text-xs text-[var(--color-text-muted)]">{result.results.length} pasos</span>
          </div>
          <div className="mt-4 grid gap-2">
            {result.results.map((item) => (
              <div key={`${item.step}-${item.action}`} className="flex items-start gap-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 px-4 py-3">
                <span className={item.status === 'ok' ? 'text-[var(--color-accent)]' : 'text-[var(--color-danger)]'}>{item.status === 'ok' ? '●' : '×'}</span>
                <div>
                  <p className="font-mono text-[10px] uppercase text-[var(--color-text-primary)]">Paso {item.step} · {item.action}</p>
                  {(item.error || item.reason) && <p className="mt-1 text-xs text-[var(--color-text-secondary)]">{item.error || item.reason}</p>}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
