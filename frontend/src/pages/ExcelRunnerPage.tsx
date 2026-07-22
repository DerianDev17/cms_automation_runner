import { useState } from 'react';
import { api } from '../services/api';

interface PreviewCase {
  identifier: string;
  module: string;
  name: string;
  description: string;
  implemented: boolean;
}

export default function ExcelRunnerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [credentials, setCredentials] = useState({ username: '', password: '', office: '0001', base_url: '' });
  const [cases, setCases] = useState<PreviewCase[]>([]);
  const [results, setResults] = useState<any[]>([]);
  const [running, setRunning] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.[0]) setFile(e.target.files[0]);
  };

  const loadExcel = async () => {
    if (!file) return;
    setStatusMsg('Procesando Excel...');
    try {
      const form = new FormData();
      form.append('excel_file', file);
      const res = await fetch('/api/excel/preview', { method: 'POST', body: form });
      const data = await res.json();
      setCases(data.cases || []);
      setStatusMsg(`${data.total || 0} casos detectados`);
    } catch (e: any) {
      setStatusMsg(`Error: ${e.message}`);
    }
  };

  const runAll = async () => {
    setRunning(true);
    const automatedCases = cases.filter((c) => c.implemented);
    const modules = automatedCases.map((c) => ({
      module_code: c.module,
      test_path: getTestPathForModule(c.module),
      credentials,
    }));

    try {
      const res = await api.executions.runBatch(modules);
      setResults(res.results || []);
      setStatusMsg(`Ejecucion completada: ${res.results.length} modulos`);
    } catch (e: any) {
      setStatusMsg(`Error: ${e.message}`);
    }
    setRunning(false);
  };

  const automatedCount = cases.filter((c) => c.implemented).length;
  const notImplementedCount = cases.filter((c) => !c.implemented).length;

  return (
    <div className="space-y-8">
      <header>
        <h2 className="text-2xl font-bold">Ejecutar desde Excel</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          Sube el guion de pruebas Excel (.xlsx) para detectar y ejecutar casos automatizados
        </p>
      </header>

      <div className="grid grid-cols-2 gap-6">
        <div className="space-y-4">
          <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5 space-y-4">
            <h3 className="text-sm font-semibold">Credenciales CMS</h3>
            <div className="grid grid-cols-2 gap-3">
              <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="Usuario" value={credentials.username} onChange={(e) => setCredentials({ ...credentials, username: e.target.value })} />
              <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" type="password" placeholder="Clave" value={credentials.password} onChange={(e) => setCredentials({ ...credentials, password: e.target.value })} />
              <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="Oficina" value={credentials.office} onChange={(e) => setCredentials({ ...credentials, office: e.target.value })} />
              <input className="bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] font-mono" placeholder="URL CMS" value={credentials.base_url} onChange={(e) => setCredentials({ ...credentials, base_url: e.target.value })} />
            </div>
          </div>

          <div className="bg-[var(--color-bg-secondary)] border border-dashed border-[var(--color-border)] rounded-lg p-8 text-center space-y-4">
            <div className="text-3xl opacity-30">⬆</div>
            <p className="text-sm text-[var(--color-text-muted)]">Arrastra o selecciona el archivo Excel</p>
            <input type="file" accept=".xlsx" onChange={handleFile} className="block mx-auto text-sm text-[var(--color-text-secondary)] file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-mono file:bg-[var(--color-accent)] file:text-[var(--color-bg-primary)] hover:file:bg-[var(--color-accent-dim)]" />
            {file && <p className="text-xs text-[var(--color-accent)] font-mono">{file.name}</p>}
          </div>

          <div className="flex gap-3">
            <button onClick={loadExcel} disabled={!file} className="flex-1 py-2.5 text-sm font-mono font-bold rounded-md bg-[var(--color-info)] text-white hover:bg-[var(--color-info)]/80 disabled:opacity-40 disabled:cursor-not-allowed transition-all">
              CARGAR Y PREVIEW
            </button>
            <button onClick={runAll} disabled={!cases.length || running} className="flex-1 py-2.5 text-sm font-mono font-bold rounded-md bg-[var(--color-accent)] text-[var(--color-bg-primary)] hover:bg-[var(--color-accent-dim)] disabled:opacity-40 disabled:cursor-not-allowed transition-all">
              {running ? 'EJECUTANDO...' : 'EJECUTAR TODO'}
            </button>
          </div>
          {statusMsg && (
            <div className={`text-sm font-mono p-3 rounded-md ${
              statusMsg.includes('Error') ? 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]' : 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]'
            }`}>
              {statusMsg}
            </div>
          )}
        </div>

        <div className="space-y-4">
          {cases.length > 0 && (
            <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg overflow-hidden">
              <div className="px-4 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
                <h3 className="text-sm font-semibold">Casos detectados ({cases.length})</h3>
                <div className="flex gap-3 text-xs font-mono">
                  <span className="text-[var(--color-accent)]">{automatedCount} automatizados</span>
                  <span className="text-[var(--color-text-muted)]">{notImplementedCount} pendientes</span>
                </div>
              </div>
              <div className="max-h-96 overflow-y-auto">
                <table className="w-full text-xs">
                  <thead className="bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]">
                    <tr>
                      <th className="text-left px-4 py-2 font-mono">Codigo</th>
                      <th className="text-left px-4 py-2">Modulo</th>
                      <th className="text-left px-4 py-2">Nombre</th>
                      <th className="text-center px-4 py-2">Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cases.map((c, i) => (
                      <tr key={i} className="border-t border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]">
                        <td className="px-4 py-2 font-mono text-[var(--color-accent)]">{c.identifier}</td>
                        <td className="px-4 py-2 font-mono">{c.module}</td>
                        <td className="px-4 py-2">{c.name}</td>
                        <td className="px-4 py-2 text-center">
                          <span className={`text-[10px] px-2 py-0.5 rounded font-mono ${
                            c.implemented
                              ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]'
                              : 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'
                          }`}>
                            {c.implemented ? 'OK' : 'N/A'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {results.length > 0 && (
            <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg overflow-hidden">
              <div className="px-4 py-3 border-b border-[var(--color-border)]">
                <h3 className="text-sm font-semibold">Resultados ({results.length})</h3>
              </div>
              <div className="max-h-64 overflow-y-auto">
                {results.map((r, i) => (
                  <div key={i} className={`flex items-center justify-between px-4 py-2.5 border-t border-[var(--color-border)] text-sm ${
                    r.status === 'ERROR' ? 'text-[var(--color-danger)]' :
                    r.status === 'COMPLETO' ? 'text-[var(--color-accent)]' :
                    'text-[var(--color-text-muted)]'
                  }`}>
                    <span className="font-mono">{r.module_code || r.error}</span>
                    <span className="font-mono text-xs">{r.status || 'ERROR'}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function getTestPathForModule(code: string): string {
  const map: Record<string, string> = {
    CM14: 'tests/e2e/test_cm14_trazabilidad_tarjetas.py',
    CM16: 'tests/e2e/test_cm16_tarjetas_por_cuentas.py',
    CM18: 'tests/e2e/test_cm18_reporte_tarjetas_por_opcion.py',
    CM19: 'tests/e2e/test_cm19_historial_tarjetas_debito.py',
    CM21: 'tests/e2e/test_cm21_reporte_consultas_clave.py',
    CM22: 'tests/e2e/test_cm22_reporte_tarjetas_por_procesos.py',
    CM44: 'tests/e2e/test_cm44_reimpresion_documentos.py',
    CM45: 'tests/e2e/test_cm45_personal.py',
    CM46: 'tests/e2e/test_cm46_reporte_lotes_pendientes.py',
    CM60: 'tests/e2e/test_cm60_reporte_tarjetas_canceladas.py',
    CM85: 'tests/e2e/test_cm85_reporte_tarjetas_emitidas.py',
    WS01: 'tests/e2e/test_ws01_movimientos_switch.py',
    WS02: 'tests/e2e/test_ws02_consulta_transacciones_switch.py',
  };
  return map[code] || '';
}
