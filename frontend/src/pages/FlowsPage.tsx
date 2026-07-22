import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import type { FlowInfo, ModuleInfo } from '../types';

interface StepState {
  code: string;
  name: string;
  implemented: boolean;
  required_data: string;
  status: 'idle' | 'running' | 'done' | 'error' | 'skipped';
  result?: string;
}

export default function FlowsPage() {
  const { flowId } = useParams<{ flowId?: string }>();
  const navigate = useNavigate();
  const [flows, setFlows] = useState<FlowInfo[]>([]);
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [selectedFlow, setSelectedFlow] = useState<FlowInfo | null>(null);
  const [steps, setSteps] = useState<StepState[]>([]);
  const [credentials, setCredentials] = useState({ username: '', password: '', office: '0001', base_url: '' });
  const [testCards, setTestCards] = useState('');
  const [testAccounts, setTestAccounts] = useState('');
  const [testClients, setTestClients] = useState('');
  const [repeatCount, setRepeatCount] = useState(1);
  const [isRunning, setIsRunning] = useState(false);
  const [currentStepIndex, setCurrentStepIndex] = useState(-1);
  const [currentRepeat, setCurrentRepeat] = useState(0);
  const [log, setLog] = useState<string[]>([]);
  const [uploadingData, setUploadingData] = useState(false);
  const [parsingSteps, setParsingSteps] = useState(false);
  const [parsedSteps, setParsedSteps] = useState<any[]>([]);
  const [stepDescription, setStepDescription] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.flows.list().then(setFlows);
    api.modules.list().then(setModules);
  }, []);

  useEffect(() => {
    if (flowId) {
      api.flows.get(flowId).then((f) => {
        setSelectedFlow(f);
        setSteps(
          f.steps.map((s: any) => {
            const mod = modules.find((m) => m.code === s.code);
            return {
              code: s.code,
              name: s.name,
              implemented: mod?.implemented ?? false,
              required_data: mod?.required_data || 'none',
              status: 'idle' as const,
            };
          })
        );
      });
    }
  }, [flowId, modules]);

  const handleTestDataUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingData(true);
    try {
      const form = new FormData();
      form.append('excel_file', file);
      const res = await fetch('/api/testdata/parse', { method: 'POST', body: form });
      const data = await res.json();
      if (data.cards?.length) setTestCards(data.cards.join(', '));
      if (data.accounts?.length) setTestAccounts(data.accounts.map((a: string) => `${a}:AH`).join(', '));
      if (data.clients?.length) setTestClients(data.clients.join(', '));
      setLog((prev) => [...prev, `[OK] Datos cargados: ${data.cards?.length || 0} tarjetas, ${data.accounts?.length || 0} cuentas, ${data.clients?.length || 0} cedulas`]);
    } catch (err: any) {
      setLog((prev) => [...prev, `[ERROR] ${err.message}`]);
    }
    setUploadingData(false);
  };

  const handleParseSteps = async () => {
    if (!stepDescription.trim() || !selectedFlow) return;
    setParsingSteps(true);
    try {
      const firstModule = selectedFlow.steps[0]?.code || '';
      const result = await api.steps.parse({ description: stepDescription, module_code: firstModule });
      setParsedSteps(result.steps || []);
      setLog((prev) => [...prev, `[OK] Pasos parseados: ${result.steps?.length || 0} acciones detectadas`]);
    } catch (err: any) {
      setLog((prev) => [...prev, `[ERROR] Parseo: ${err.message}`]);
    }
    setParsingSteps(false);
  };

  const handleExecuteParsedSteps = async () => {
    if (!parsedSteps.length || !selectedFlow) return;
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
        result.results.forEach((r: any) => {
          const statusIcon = r.status === 'ok' ? 'OK' : 'FAIL';
          setLog((prev) => [...prev, `  [${statusIcon}] Step ${r.step}: ${r.action} ${r.selector || ''} — ${r.error || r.reason || ''}`]);
        });
      }
      setLog((prev) => [...prev, `=== Fin ejecucion pasos: ${result.status} ===`]);
    } catch (err: any) {
      setLog((prev) => [...prev, `[ERROR] Ejecucion pasos: ${err.message}`]);
    }
    setIsRunning(false);
  };

  const executeStep = async (stepIndex: number) => {
    const step = steps[stepIndex];
    if (!step.implemented) return;

    setCurrentStepIndex(stepIndex);
    setSteps((prev) => prev.map((s, i) => (i === stepIndex ? { ...s, status: 'running' } : s)));
    setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${currentRepeat + 1}] ${step.code} - ${step.name}`]);

    const mod = modules.find((m) => m.code === step.code);
    const testPath = mod ? `tests/e2e/${getTestFile(mod.code)}` : '';

    try {
      const result = await api.executions.run({
        module_code: step.code,
        test_path: testPath,
        credentials,
        test_cards: testCards,
        test_accounts: testAccounts,
        test_clients: testClients,
      });
      setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${currentRepeat + 1}] ${step.code}: ${result.status}`]);
      setSteps((prev) =>
        prev.map((s, i) =>
          i === stepIndex
            ? { ...s, status: result.status === 'COMPLETO' ? 'done' : result.status === 'SKIPPED' ? 'skipped' : 'error', result: result.status }
            : s
        )
      );
    } catch (e: any) {
      setLog((prev) => [...prev, `[${new Date().toLocaleTimeString()}] [R${currentRepeat + 1}] ${step.code}: ERROR - ${e.message}`]);
      setSteps((prev) =>
        prev.map((s, i) => (i === stepIndex ? { ...s, status: 'error', result: e.message } : s))
      );
    }
  };

  const executeAll = async () => {
    setIsRunning(true);
    setLog([]);
    const impl = steps.filter((s) => s.implemented);
    setLog((prev) => [...prev, `=== Iniciando ${impl.length} pasos x ${repeatCount} repeticiones ===`]);

    for (let r = 0; r < repeatCount; r++) {
      setCurrentRepeat(r);
      setLog((prev) => [...prev, `--- Repeticion ${r + 1}/${repeatCount} ---`]);
      setSteps((prev) => prev.map((s) => ({ ...s, status: 'idle' })));
      for (let i = 0; i < steps.length; i++) {
        if (steps[i].implemented) {
          await executeStep(i);
        }
      }
    }

    setLog((prev) => [...prev, `=== Ejecucion completada: ${repeatCount} repeticiones ===`]);
    setIsRunning(false);
    setCurrentStepIndex(-1);
    setCurrentRepeat(0);
  };

  const totalImplemented = steps.filter((s) => s.implemented).length;
  const completedCount = steps.filter((s) => s.status === 'done').length;
  const failedCount = steps.filter((s) => s.status === 'error').length;
  const progress = totalImplemented > 0 ? Math.round(((completedCount + (currentStepIndex >= 0 ? 1 : 0)) / totalImplemented) * 100) : 0;

  const needsCards = steps.some((s) => s.required_data === 'cards');
  const needsAccounts = steps.some((s) => s.required_data === 'accounts');
  const needsClients = steps.some((s) => s.required_data === 'clients');
  const needsParams = steps.some((s) => s.required_data === 'params');
  const dataFieldCount = [needsCards, needsAccounts, needsClients, needsParams].filter(Boolean).length;

  if (flowId && !selectedFlow) {
    return <div className="animate-pulse text-[var(--color-accent)] text-lg font-mono p-8">Cargando flujo...</div>;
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
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {flows.map((flow) => (
            <button
              key={flow.id}
              onClick={() => navigate(`/flows/${flow.id}`)}
              className="text-left bg-[var(--color-bg-secondary)] border border-[var(--color-border)] hover:border-[var(--color-accent-dim)] rounded-lg p-5 transition-all"
            >
              <h4 className="text-sm font-semibold">{flow.name}</h4>
              <p className="text-xs text-[var(--color-text-secondary)] mt-1">{flow.description}</p>
              <div className="mt-2 flex gap-1">
                {flow.steps.map((s) => (
                  <span key={s.code} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] font-mono">
                    {s.code}
                  </span>
                ))}
              </div>
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <header className="flex items-center justify-between">
        <div>
          <button onClick={() => navigate('/flows')} className="text-xs text-[var(--color-text-muted)] hover:text-[var(--color-accent)] transition-colors mb-1">
            ← Volver a procesos
          </button>
          <h2 className="text-2xl font-bold">{selectedFlow!.name}</h2>
          <p className="text-sm text-[var(--color-text-secondary)]">{selectedFlow!.description}</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <label className="text-[10px] text-[var(--color-text-muted)] font-mono uppercase">Repetir</label>
            <input
              type="number"
              min={1}
              max={99}
              value={repeatCount}
              onChange={(e) => setRepeatCount(Math.max(1, parseInt(e.target.value) || 1))}
              disabled={isRunning}
              className="w-14 bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-2 py-1.5 text-xs text-[var(--color-text-primary)] font-mono text-center"
            />
            <span className="text-[10px] text-[var(--color-text-muted)] font-mono">vez/veces</span>
          </div>
          <button
            onClick={executeAll}
            disabled={isRunning}
            className={`px-6 py-3 font-mono text-sm font-bold rounded-md transition-all ${
              isRunning
                ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] cursor-not-allowed'
                : 'bg-[var(--color-accent)] text-[var(--color-bg-primary)] hover:bg-[var(--color-accent-dim)] hover:shadow-[0_0_20px_rgba(0,229,160,0.2)]'
            }`}
          >
            {isRunning ? `R${currentRepeat + 1}/${repeatCount}...` : 'EJECUTAR TODO'}
          </button>
        </div>
      </header>

      {isRunning && (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-info)]/30 rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--color-info)]">
              Repeticion {currentRepeat + 1}/{repeatCount} · Paso {currentStepIndex + 1}/{totalImplemented}: {steps[currentStepIndex]?.code}
            </span>
            <span className="text-[var(--color-text-secondary)]">{progress}%</span>
          </div>
          <div className="h-1.5 bg-[var(--color-bg-tertiary)] rounded-full overflow-hidden">
            <div className="h-full bg-[var(--color-info)] rounded-full transition-all duration-500 animate-pulse" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      {completedCount > 0 && !isRunning && (
        <div className={`text-sm font-mono p-3 rounded-md flex items-center gap-3 ${
          failedCount > 0 ? 'bg-[var(--color-warning)]/10 text-[var(--color-warning)] border border-[var(--color-warning)]/30' :
          'bg-[var(--color-accent)]/10 text-[var(--color-accent)] border border-[var(--color-accent)]/30'
        }`}>
          <span className="text-lg">{failedCount > 0 ? '⚠' : '✓'}</span>
          <span>Completado: {completedCount} OK · {failedCount} fallos · {repeatCount} repeticion(es)</span>
        </div>
      )}

      <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5 grid grid-cols-4 gap-3">
        <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="Usuario CMS" value={credentials.username} onChange={(e) => setCredentials({ ...credentials, username: e.target.value })} />
        <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" type="password" placeholder="Clave CMS" value={credentials.password} onChange={(e) => setCredentials({ ...credentials, password: e.target.value })} />
        <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="Oficina" value={credentials.office} onChange={(e) => setCredentials({ ...credentials, office: e.target.value })} />
        <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="URL base CMS" value={credentials.base_url} onChange={(e) => setCredentials({ ...credentials, base_url: e.target.value })} />
      </div>

      {dataFieldCount > 0 && (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5 space-y-3">
          <div className="flex items-center justify-between">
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
          <div className={`grid gap-3 ${dataFieldCount <= 2 ? 'grid-cols-2' : 'grid-cols-3'}`}>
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
              <div className="col-span-2">
                <label className="text-[10px] text-[var(--color-text-muted)] font-mono mb-1 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-danger)]" />
                  Parametros CM85 (obligatorio) — Formato: BIN,modelo,fecha
                </label>
                <input className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-xs text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="423216,VISA CLASICA,2025/09/17" />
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
                <span className="text-[var(--color-text-secondary)] truncate flex-1">{s.selector || s.description}</span>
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
            className={`flex items-center justify-between bg-[var(--color-bg-secondary)] border rounded-lg p-4 transition-all duration-200 ${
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
            <div className="flex items-center gap-3">
              {!step.implemented && <span className="text-[10px] text-[var(--color-warning)] bg-[#3d2e00] px-2 py-0.5 rounded font-mono">PENDIENTE</span>}
              {step.status === 'done' && <span className="text-[10px] text-[var(--color-accent)] bg-[var(--color-accent)]/10 px-2 py-0.5 rounded font-mono">EXITO</span>}
              <button
                onClick={() => executeStep(i)}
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

function getTestFile(code: string): string {
  const map: Record<string, string> = {
    CM01: 'test_cm01_solicitud.py', CM02: 'test_cm02_adicional.py', CM03: 'test_cm03_entrega.py',
    CM04: 'test_cm04_suspension.py', CM06: 'test_cm06_mantenimiento.py', CM07: 'test_cm07_recepcion.py',
    CM08: 'test_cm08_renovacion.py', CM10: 'test_cm10_emision.py', CM11: 'test_cm11_cambio_clave.py',
    CM13: 'test_cm13_activacion.py', CM14: 'test_cm14_trazabilidad_tarjetas.py',
    CM16: 'test_cm16_tarjetas_por_cuentas.py', CM17: 'test_cm17_costos.py',
    CM18: 'test_cm18_reporte_tarjetas_por_opcion.py', CM19: 'test_cm19_historial_tarjetas_debito.py',
    CM21: 'test_cm21_reporte_consultas_clave.py', CM22: 'test_cm22_reporte_tarjetas_por_procesos.py',
    CM44: 'test_cm44_reimpresion_documentos.py', CM45: 'test_cm45_personal.py',
    CM46: 'test_cm46_reporte_lotes_pendientes.py', CM60: 'test_cm60_reporte_tarjetas_canceladas.py',
    CM63: 'test_cm63_desbloqueo.py', CM70: 'test_cm70_innominada.py',
    CM83: 'test_cm83_cupos_oficina.py', CM85: 'test_cm85_reporte_tarjetas_emitidas.py',
    CM86: 'test_cm86_impresion_innominada.py', CM87: 'test_cm87_historia_oficina.py',
    CM88: 'test_cm88_anuladas_suspendidas.py', CM89: 'test_cm89_vencer.py',
    CM97: 'test_cm97_bin.py', CMA4: 'test_cma4_emitidas_producto.py',
    CMB7: 'test_cmb7_adicional_innominada.py', CMC2: 'test_cmc2_reposicion.py',
    MD16: 'test_md16_autorizaciones.py',
    WS01: 'test_ws01_movimientos_switch.py', WS02: 'test_ws02_consulta_transacciones_switch.py',
  };
  return map[code] || '';
}
