import { useEffect, useState } from 'react';
import { api } from '../services/api';

interface EvidenceFile {
  name: string;
  relative_path: string;
  size: number;
  suffix: string;
}

interface RunInfo {
  run_id: string;
  files: EvidenceFile[];
  modules: Record<string, EvidenceFile[]>;
}

export default function EvidencePage() {
  const [runs, setRuns] = useState<RunInfo[]>([]);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [expandedRun, setExpandedRun] = useState<string | null>(null);
  const [expandedModule, setExpandedModule] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.evidence.runs().then(async (runList) => {
      const enriched: RunInfo[] = [];
      for (const r of runList) {
        try {
          const data = await api.evidence.list(r.run_id);
          const files: EvidenceFile[] = data.files || [];
          const modules: Record<string, EvidenceFile[]> = {};
          for (const f of files) {
            const parts = f.relative_path.split('/');
            if (parts.length >= 2) {
              const mod = parts[1];
              if (!modules[mod]) modules[mod] = [];
              modules[mod].push(f);
            } else {
              if (!modules['_root']) modules['_root'] = [];
              modules['_root'].push(f);
            }
          }
          enriched.push({ run_id: r.run_id, files, modules });
        } catch {
          enriched.push({ run_id: r.run_id, files: [], modules: {} });
        }
      }
      setRuns(enriched.sort((a, b) => b.run_id.localeCompare(a.run_id)));
      setLoading(false);
    });
  }, []);

  const isImage = (suffix: string) => ['.png', '.jpg', '.jpeg'].includes(suffix);
  const isVideo = (suffix: string) => ['.webm', '.mp4'].includes(suffix);
  const isText = (suffix: string) => ['.txt', '.html'].includes(suffix);

  const totalFiles = runs.reduce((sum, r) => sum + r.files.length, 0);
  const totalModules = runs.reduce((sum, r) => sum + Object.keys(r.modules).length, 0);

  if (loading) return <div className="animate-pulse text-[var(--color-accent)] text-lg font-mono p-8">Cargando evidencias...</div>;

  return (
    <div className="space-y-8">
      <header>
        <h2 className="text-2xl font-bold">Evidencias</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          {runs.length} ejecuciones · {totalModules} modulos · {totalFiles} archivos
        </p>
      </header>

      {runs.length === 0 ? (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-12 text-center">
          <div className="text-3xl opacity-20 mb-3">◉</div>
          <p className="text-[var(--color-text-muted)] text-sm">No hay evidencias generadas aun</p>
          <p className="text-xs text-[var(--color-text-muted)] mt-1">Las evidencias apareceran aqui tras ejecutar pruebas</p>
        </div>
      ) : (
        <div className="flex gap-4">
          <div className="w-72 flex-shrink-0 space-y-2">
            {runs.map((run) => (
              <div key={run.run_id}>
                <button
                  onClick={() => setExpandedRun(expandedRun === run.run_id ? null : run.run_id)}
                  className={`w-full text-left px-3 py-2.5 rounded text-xs transition-all flex items-center justify-between ${
                    expandedRun === run.run_id
                      ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)] border border-[var(--color-accent-dim)]'
                      : 'bg-[var(--color-bg-secondary)] text-[var(--color-text-secondary)] border border-[var(--color-border)] hover:border-[var(--color-text-muted)]'
                  }`}
                >
                  <div>
                    <div className="font-mono font-medium">{formatRunId(run.run_id)}</div>
                    <div className="text-[10px] text-[var(--color-text-muted)] mt-0.5">
                      {Object.keys(run.modules).length} modulos · {run.files.length} archivos
                    </div>
                  </div>
                  <span className={`text-[10px] transition-transform ${expandedRun === run.run_id ? 'rotate-90' : ''}`}>▶</span>
                </button>
                {expandedRun === run.run_id && (
                  <div className="ml-3 mt-1 space-y-1 border-l border-[var(--color-border)] pl-3">
                    {Object.entries(run.modules).map(([mod, modFiles]) => (
                      <div key={mod}>
                        <button
                          onClick={() => setExpandedModule(expandedModule === `${run.run_id}-${mod}` ? null : `${run.run_id}-${mod}`)}
                          className="w-full text-left px-2 py-1.5 rounded text-[11px] font-mono text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] transition-colors flex items-center justify-between"
                        >
                          <span>{mod === '_root' ? '📄 Raiz' : `◫ ${mod}`}</span>
                          <span className="text-[10px]">{modFiles.length}</span>
                        </button>
                        {expandedModule === `${run.run_id}-${mod}` && (
                          <div className="ml-3 space-y-0.5">
                            {modFiles.map((f) => (
                              <button
                                key={f.relative_path}
                                onClick={() => setSelectedFile(f.relative_path)}
                                className={`w-full text-left px-2 py-1 rounded text-[10px] font-mono transition-all truncate block ${
                                  selectedFile === f.relative_path
                                    ? 'text-[var(--color-accent)] bg-[var(--color-accent)]/5'
                                    : 'text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]'
                                }`}
                              >
                                {isImage(f.suffix) ? '🖼' : isVideo(f.suffix) ? '▶' : '📝'} {f.name}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="flex-1">
            {selectedFile ? (
              <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-mono text-[var(--color-accent)] break-all">{selectedFile}</h4>
                  <button onClick={() => setSelectedFile(null)} className="text-xs text-[var(--color-text-muted)] hover:text-[var(--color-danger)] font-mono">
                    ✕ CERRAR
                  </button>
                </div>
                {isImage(selectedFile.substring(selectedFile.lastIndexOf('.'))) && (
                  <img src={api.evidence.fileUrl(selectedFile)} alt="evidence" className="max-w-full rounded border border-[var(--color-border)]" />
                )}
                {isVideo(selectedFile.substring(selectedFile.lastIndexOf('.'))) && (
                  <video controls className="max-w-full rounded border border-[var(--color-border)]">
                    <source src={api.evidence.fileUrl(selectedFile)} />
                  </video>
                )}
                {isText(selectedFile.substring(selectedFile.lastIndexOf('.'))) && (
                  <iframe src={api.evidence.fileUrl(selectedFile)} className="w-full h-[70vh] rounded border border-[var(--color-border)] bg-white" />
                )}
              </div>
            ) : (
              <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-12 text-center">
                <div className="text-3xl opacity-20 mb-3">◉</div>
                <p className="text-[var(--color-text-muted)] text-sm">Selecciona un archivo para previsualizarlo</p>
                <p className="text-xs text-[var(--color-text-muted)] mt-1">Screenshots, videos y reportes HTML se renderizan aqui</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function formatRunId(runId: string): string {
  if (runId === 'imagenes') return runId;
  if (runId.length === 15 && runId.includes('_')) {
    const [date, time] = runId.split('_');
    const y = date.slice(0, 4);
    const m = date.slice(4, 6);
    const d = date.slice(6, 8);
    const hh = time.slice(0, 2);
    const mm = time.slice(2, 4);
    const ss = time.slice(4, 6);
    return `${y}-${m}-${d} ${hh}:${mm}:${ss}`;
  }
  return runId;
}
