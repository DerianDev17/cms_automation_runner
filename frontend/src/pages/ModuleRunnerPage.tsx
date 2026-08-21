import { useCallback, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api, getErrorMessage } from '../services/api';
import type {
  Credentials,
  ExecutionResult,
  ModuleCaseInfo,
  ModuleInfo,
} from '../types';

const EMPTY_CREDENTIALS: Credentials = {
  username: '',
  password: '',
  office: '0001',
  base_url: '',
};

const INPUT_CLASS =
  'w-full bg-[var(--color-bg-primary)] border border-[var(--color-border)] rounded-md px-3 py-2.5 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:outline-none focus:border-[var(--color-accent-dim)] focus:ring-1 focus:ring-[var(--color-accent-dim)] font-mono';

function caseTitle(name: string, module: ModuleInfo): string {
  const normalized = name
    .replace(/^test_/, '')
    .replace(new RegExp(`^${module.code.toLowerCase()}_?`, 'i'), '');
  if (normalized === 'run') return `Flujo principal de ${module.name}`;

  const title = normalized.replaceAll('_', ' ');
  return title.charAt(0).toUpperCase() + title.slice(1);
}

function statusClass(status: string): string {
  if (status === 'COMPLETO') return 'text-[var(--color-accent)] border-[var(--color-accent-dim)] bg-[var(--color-accent)]/5';
  if (status === 'SKIPPED') return 'text-[var(--color-warning)] border-[var(--color-warning)]/40 bg-[var(--color-warning)]/5';
  return 'text-[var(--color-danger)] border-[var(--color-danger)]/40 bg-[var(--color-danger)]/5';
}

function ModuleRunner({ moduleCode }: { moduleCode: string }) {
  const [selectedCase, setSelectedCase] = useState<string>('');
  const [credentials, setCredentials] = useState<Credentials>(EMPTY_CREDENTIALS);
  const [testCards, setTestCards] = useState('');
  const [testAccounts, setTestAccounts] = useState('');
  const [testClients, setTestClients] = useState('');
  const [fixtureFile, setFixtureFile] = useState<File | null>(null);
  const [result, setResult] = useState<ExecutionResult | null>(null);
  const [running, setRunning] = useState(false);
  const [executionError, setExecutionError] = useState('');

  const loadModule = useCallback(async () => {
    const [module, caseResponse] = await Promise.all([
      api.modules.get(moduleCode),
      api.modules.cases(moduleCode),
    ]);
    return { module, cases: caseResponse.cases, moduleCode };
  }, [moduleCode]);
  const { data, error: loadError, loading, reload } = useAsyncResource(loadModule);
  const module = data?.moduleCode === moduleCode ? data.module : null;
  const cases: ModuleCaseInfo[] = data?.moduleCode === moduleCode ? data.cases : [];
  const effectiveSelectedCase = cases.some((item) => item.case_id === selectedCase)
    ? selectedCase
    : cases.length === 1
      ? cases[0].case_id
      : '';

  const executeCases = async () => {
    if (!module || cases.length === 0) return;

    setRunning(true);
    setResult(null);
    setExecutionError('');
    try {
      if (module.required_data === 'params' && fixtureFile) {
        await api.data.upload(module.code.toLowerCase(), fixtureFile);
      }
      const execution = await api.executions.run({
        module_code: module.code,
        case_id: effectiveSelectedCase || undefined,
        credentials,
        test_cards: testCards,
        test_accounts: testAccounts,
        test_clients: testClients,
      });
      setResult(execution);
    } catch (executionError: unknown) {
      setExecutionError(getErrorMessage(executionError));
    } finally {
      setRunning(false);
    }
  };

  if (loading || (!data && !loadError)) {
    return <LoadingState label={`Cargando ${moduleCode}...`} />;
  }

  if (loadError || !module) {
    return (
      <div className="max-w-2xl space-y-4">
        <PageState
          title={`No se pudo cargar ${moduleCode}`}
          detail={loadError || 'Modulo no encontrado'}
          tone="danger"
          actionLabel="REINTENTAR"
          onAction={reload}
        />
        <Link to="/modules" className="inline-block mt-4 text-xs text-[var(--color-info)] hover:underline">
          ← Volver al catalogo
        </Link>
      </div>
    );
  }

  const selectedLabel = effectiveSelectedCase
    ? caseTitle(cases.find((item) => item.case_id === effectiveSelectedCase)?.name || effectiveSelectedCase, module)
    : `Todos los casos (${cases.length})`;

  return (
    <div className="max-w-[1400px] space-y-6">
      <header className="relative overflow-hidden border border-[var(--color-border)] rounded-xl bg-[var(--color-bg-secondary)] p-6">
        <div className="absolute inset-y-0 left-0 w-1 bg-[var(--color-accent)]" />
        <div className="absolute -right-16 -top-20 h-48 w-48 rounded-full border border-[var(--color-accent)]/10" />
        <div className="relative flex items-start justify-between gap-6">
          <div>
            <Link to="/modules" className="text-[11px] font-mono text-[var(--color-text-muted)] hover:text-[var(--color-accent)] transition-colors">
              ← CATALOGO DE MODULOS
            </Link>
            <div className="flex items-center gap-3 mt-4">
              <span className="px-2.5 py-1 rounded bg-[var(--color-accent)]/10 text-[var(--color-accent)] font-mono font-bold text-sm">
                {module.code}
              </span>
              <span className="text-[10px] uppercase tracking-[0.18em] text-[var(--color-text-muted)]">{module.category}</span>
            </div>
            <h2 className="text-3xl font-bold mt-3 tracking-tight">{module.name}</h2>
            <p className="text-sm text-[var(--color-text-secondary)] mt-2">
              Selecciona un caso, configura el contexto y ejecuta la automatizacion real.
            </p>
          </div>
          <div className="hidden md:block text-right">
            <div className="flex items-center justify-end gap-2 text-xs font-mono text-[var(--color-accent)]">
              <span className="w-2 h-2 rounded-full bg-[var(--color-accent)] animate-pulse" />
              RUNNER LISTO
            </div>
            <p className="text-[11px] text-[var(--color-text-muted)] mt-2">{cases.length} caso{cases.length === 1 ? '' : 's'} detectado{cases.length === 1 ? '' : 's'}</p>
          </div>
        </div>
      </header>

      <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1.15fr)_minmax(360px,0.85fr)] gap-6 items-start">
        <div className="space-y-6 min-w-0">
          <section className="border border-[var(--color-border)] rounded-xl bg-[var(--color-bg-secondary)] overflow-hidden">
            <div className="px-5 py-4 border-b border-[var(--color-border)] flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold">Casos automatizados</h3>
                <p className="text-[11px] text-[var(--color-text-muted)] mt-1">Descubiertos desde la suite pytest del modulo</p>
              </div>
              <span className="text-xs font-mono text-[var(--color-info)]">{cases.length.toString().padStart(2, '0')}</span>
            </div>

            {cases.length === 0 ? (
              <div className="p-8 text-center text-sm text-[var(--color-warning)]">
                El modulo esta catalogado, pero no se encontraron casos pytest ejecutables.
              </div>
            ) : (
              <div className="p-3 space-y-2" role="radiogroup" aria-label="Caso a ejecutar">
                {cases.length > 1 && (
                  <label className={`flex items-center gap-4 rounded-lg border p-4 cursor-pointer transition-colors ${effectiveSelectedCase === '' ? 'border-[var(--color-accent-dim)] bg-[var(--color-accent)]/5' : 'border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]'}`}>
                    <input
                      type="radio"
                      name="case"
                      value=""
                      checked={effectiveSelectedCase === ''}
                      onChange={() => setSelectedCase('')}
                      className="accent-[var(--color-accent)]"
                    />
                    <div className="flex-1">
                      <div className="text-sm font-medium">Todos los casos</div>
                      <div className="text-[11px] text-[var(--color-text-muted)] font-mono mt-1">EJECUCION COMPLETA · {cases.length} CASOS</div>
                    </div>
                  </label>
                )}

                {cases.map((testCase) => (
                  <label
                    key={testCase.case_id}
                    className={`flex items-center gap-4 rounded-lg border p-4 cursor-pointer transition-colors ${effectiveSelectedCase === testCase.case_id ? 'border-[var(--color-accent-dim)] bg-[var(--color-accent)]/5' : 'border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]'}`}
                  >
                    <input
                      type="radio"
                      name="case"
                      value={testCase.case_id}
                      checked={effectiveSelectedCase === testCase.case_id}
                      onChange={() => setSelectedCase(testCase.case_id)}
                      className="accent-[var(--color-accent)]"
                    />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium text-[var(--color-text-primary)]">{caseTitle(testCase.name, module)}</div>
                      <div className="text-[11px] text-[var(--color-text-muted)] font-mono mt-1 truncate">{testCase.case_id}</div>
                    </div>
                    <span className="text-[10px] font-mono text-[var(--color-text-muted)]">L{testCase.line_number}</span>
                  </label>
                ))}
              </div>
            )}
          </section>

          <section className="border border-[var(--color-border)] rounded-xl bg-[#090d12] overflow-hidden">
            <div className="px-5 py-3 border-b border-[var(--color-border)] bg-[var(--color-bg-secondary)] flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-[var(--color-danger)]/70" />
                <span className="w-2 h-2 rounded-full bg-[var(--color-warning)]/70" />
                <span className="w-2 h-2 rounded-full bg-[var(--color-accent)]/70" />
                <h3 className="text-xs font-mono text-[var(--color-text-secondary)] ml-2">SALIDA DE EJECUCION</h3>
              </div>
              {result && <span className="text-[10px] font-mono text-[var(--color-text-muted)]">RUN {result.run_id}</span>}
            </div>

            {result ? (
              <div>
                <div className={`m-4 border rounded-lg p-4 flex items-center justify-between ${statusClass(result.status)}`}>
                  <div>
                    <div className="text-xs font-mono">ESTADO FINAL</div>
                    <div className="text-lg font-bold mt-1">{result.status}</div>
                  </div>
                  <div className="text-right text-[11px] font-mono opacity-80">
                    <div>{result.module_code}</div>
                    <div className="mt-1">codigo {result.returncode ?? '-'}</div>
                  </div>
                </div>
                <pre className="px-5 pb-5 max-h-96 overflow-auto whitespace-pre-wrap break-words text-xs leading-relaxed font-mono text-[var(--color-text-secondary)]">
                  {result.stdout || result.stderr || 'La ejecucion no produjo salida.'}
                </pre>
                {result.stderr && result.stdout && (
                  <details className="border-t border-[var(--color-border)] px-5 py-3">
                    <summary className="cursor-pointer text-xs font-mono text-[var(--color-danger)]">Ver stderr</summary>
                    <pre className="mt-3 whitespace-pre-wrap break-words text-xs text-[var(--color-text-secondary)]">{result.stderr}</pre>
                  </details>
                )}
              </div>
            ) : (
              <div className="min-h-48 flex items-center justify-center p-8 text-center">
                <div>
                  <div className="text-2xl text-[var(--color-text-muted)] opacity-40">›_</div>
                  <p className="text-sm text-[var(--color-text-muted)] mt-3">
                    {running ? 'Pytest esta ejecutando el caso seleccionado...' : 'La salida de pytest aparecera aqui.'}
                  </p>
                </div>
              </div>
            )}
          </section>
        </div>

        <aside className="xl:sticky xl:top-8 border border-[var(--color-border)] rounded-xl bg-[var(--color-bg-secondary)] overflow-hidden">
          <div className="px-5 py-4 border-b border-[var(--color-border)]">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">Contexto de ejecucion</h3>
              <span className="text-[10px] font-mono text-[var(--color-accent)]">CMS ENV</span>
            </div>
            <p className="text-[11px] text-[var(--color-text-muted)] mt-1">Las credenciales solo se envian al proceso de prueba.</p>
          </div>

          <div className="p-5 space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="space-y-1.5">
                <span className="text-[11px] text-[var(--color-text-secondary)]">Usuario</span>
                <input
                  className={INPUT_CLASS}
                  value={credentials.username}
                  onChange={(event) => setCredentials({ ...credentials, username: event.target.value })}
                  placeholder="usuario CMS"
                  autoComplete="username"
                />
              </label>
              <label className="space-y-1.5">
                <span className="text-[11px] text-[var(--color-text-secondary)]">Clave</span>
                <input
                  className={INPUT_CLASS}
                  type="password"
                  value={credentials.password}
                  onChange={(event) => setCredentials({ ...credentials, password: event.target.value })}
                  placeholder="••••••••"
                  autoComplete="current-password"
                />
              </label>
              <label className="space-y-1.5">
                <span className="text-[11px] text-[var(--color-text-secondary)]">Oficina</span>
                <input
                  className={INPUT_CLASS}
                  value={credentials.office}
                  onChange={(event) => setCredentials({ ...credentials, office: event.target.value })}
                  placeholder="0001"
                />
              </label>
              <label className="space-y-1.5">
                <span className="text-[11px] text-[var(--color-text-secondary)]">URL CMS</span>
                <input
                  className={INPUT_CLASS}
                  type="url"
                  value={credentials.base_url}
                  onChange={(event) => setCredentials({ ...credentials, base_url: event.target.value })}
                  placeholder="https://cms..."
                />
              </label>
            </div>

            <div className="border-t border-[var(--color-border)] pt-5">
              <div className="flex items-center justify-between mb-3">
                <span className="text-[11px] uppercase tracking-wider text-[var(--color-text-secondary)]">Datos del caso</span>
                <span className="text-[10px] font-mono text-[var(--color-info)]">{module.required_data.toUpperCase()}</span>
              </div>

              {module.required_data === 'cards' && (
                <label className="space-y-1.5 block">
                  <span className="text-[11px] text-[var(--color-text-secondary)]">Tarjetas</span>
                  <textarea className={`${INPUT_CLASS} min-h-24 resize-y`} value={testCards} onChange={(event) => setTestCards(event.target.value)} placeholder="Una o varias tarjetas separadas por coma" />
                </label>
              )}
              {module.required_data === 'accounts' && (
                <label className="space-y-1.5 block">
                  <span className="text-[11px] text-[var(--color-text-secondary)]">Cuentas</span>
                  <textarea className={`${INPUT_CLASS} min-h-24 resize-y`} value={testAccounts} onChange={(event) => setTestAccounts(event.target.value)} placeholder="Cuenta:tipo, por ejemplo 123456:AH" />
                </label>
              )}
              {module.required_data === 'clients' && (
                <label className="space-y-1.5 block">
                  <span className="text-[11px] text-[var(--color-text-secondary)]">Clientes</span>
                  <textarea className={`${INPUT_CLASS} min-h-24 resize-y`} value={testClients} onChange={(event) => setTestClients(event.target.value)} placeholder="Identificaciones separadas por coma" />
                </label>
              )}
              {module.required_data === 'params' && (
                <label className="block rounded-md border border-dashed border-[var(--color-border)] bg-[var(--color-bg-primary)] p-3 cursor-pointer hover:border-[var(--color-info)]/60 transition-colors">
                  <span className="text-[11px] text-[var(--color-text-secondary)] block">Fixture CSV del modulo</span>
                  <span className="text-[10px] text-[var(--color-text-muted)] block mt-1">
                    {fixtureFile ? fixtureFile.name : 'Selecciona un CSV o usa el fixture existente'}
                  </span>
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    className="mt-3 block w-full text-[10px] text-[var(--color-text-muted)] file:mr-3 file:rounded file:border-0 file:bg-[var(--color-info)]/10 file:px-3 file:py-1.5 file:text-[var(--color-info)] file:font-mono"
                    onChange={(event) => setFixtureFile(event.target.files?.[0] || null)}
                  />
                </label>
              )}
              {module.required_data === 'none' && (
                <div className="rounded-md border border-[var(--color-border)] bg-[var(--color-bg-primary)] p-3 text-[11px] text-[var(--color-text-muted)] leading-relaxed">
                  Este modulo usa la configuracion general y no requiere una lista de datos adicional.
                </div>
              )}
            </div>

            {executionError && (
              <div role="alert" className="rounded-md border border-[var(--color-danger)]/40 bg-[var(--color-danger)]/5 px-3 py-2.5 text-xs text-[var(--color-danger)]">
                {executionError}
              </div>
            )}

            <button
              type="button"
              data-testid="run-module-cases"
              onClick={executeCases}
              disabled={running || cases.length === 0}
              className="w-full rounded-md bg-[var(--color-accent)] px-4 py-3 text-sm font-mono font-bold text-[var(--color-bg-primary)] transition-all hover:bg-[#20f2b4] hover:shadow-[0_0_24px_rgba(0,229,160,0.18)] disabled:opacity-40 disabled:cursor-not-allowed disabled:shadow-none"
            >
              {running ? 'EJECUTANDO PYTEST...' : effectiveSelectedCase ? 'EJECUTAR CASO' : 'EJECUTAR TODOS'}
            </button>
            <p className="text-[10px] text-center text-[var(--color-text-muted)] truncate">Seleccion: {selectedLabel}</p>

            {result?.evidence_path && (
              <Link to="/evidence" className="block text-center text-xs text-[var(--color-info)] hover:underline">
                Abrir evidencias de la ejecucion →
              </Link>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export default function ModuleRunnerPage() {
  const { moduleCode } = useParams<{ moduleCode: string }>();

  if (!moduleCode) {
    return (
      <PageState
        title="Codigo de modulo no valido"
        detail="Vuelve al catalogo y selecciona un modulo disponible."
        tone="danger"
      />
    );
  }

  return <ModuleRunner key={moduleCode} moduleCode={moduleCode.toUpperCase()} />;
}
