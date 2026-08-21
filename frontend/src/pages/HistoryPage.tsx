import { useEffect, useState } from 'react';
import { api } from '../services/api';
import type { ExecutionResult } from '../types';

export default function HistoryPage() {
  const [history, setHistory] = useState<ExecutionResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.executions.history(50).then((h) => {
      setHistory(h.reverse());
      setLoading(false);
    });
  }, []);

  if (loading) return <div className="animate-pulse text-[var(--color-accent)] text-lg font-mono p-8">Cargando historial...</div>;

  return (
    <div className="space-y-8">
      <header>
        <h2 className="text-2xl font-bold">Historial de Ejecuciones</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          Ultimas ejecuciones realizadas desde la API
        </p>
      </header>

      {history.length === 0 ? (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-12 text-center">
          <p className="text-[var(--color-text-muted)] text-sm">No hay ejecuciones registradas aun</p>
        </div>
      ) : (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]">
              <tr>
                <th className="text-left px-4 py-3 font-mono text-xs">Run ID</th>
                <th className="text-left px-4 py-3 text-xs">Modulo</th>
                <th className="text-left px-4 py-3 text-xs">Estado</th>
                <th className="text-left px-4 py-3 text-xs">Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h, i) => (
                <tr key={i} className="border-t border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]">
                  <td className="px-4 py-3 font-mono text-xs text-[var(--color-info)]">{h.run_id}</td>
                  <td className="px-4 py-3 font-mono text-xs">{h.module_code}</td>
                  <td className="px-4 py-3">
                    <span className={`text-[10px] px-2 py-0.5 rounded font-mono font-bold ${
                      h.status === 'COMPLETO' ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]' :
                      h.status === 'SKIPPED' ? 'bg-[var(--color-warning)]/10 text-[var(--color-warning)]' :
                      h.status === 'ERROR' ? 'bg-[var(--color-danger)]/10 text-[var(--color-danger)]' :
                      'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'
                    }`}>{h.status}</span>
                  </td>
                  <td className="px-4 py-3 text-xs text-[var(--color-text-muted)] font-mono">{h.timestamp ? new Date(h.timestamp).toLocaleString() : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
