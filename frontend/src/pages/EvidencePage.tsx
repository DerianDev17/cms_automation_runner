import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api, getErrorMessage } from '../services/api';
import type { EvidenceFile } from '../types';
import { formatRunId } from '../utils/text';

interface RunInfo {
  run_id: string;
  files: EvidenceFile[];
  modules: Record<string, EvidenceFile[]>;
}

interface DocumentPreviewState {
  path: string;
  content: string;
  error: string;
}

function fileSuffix(path: string): string {
  return path.substring(path.lastIndexOf('.')).toLowerCase();
}

function isImage(suffix: string): boolean {
  return ['.png', '.jpg', '.jpeg'].includes(suffix.toLowerCase());
}

function isVideo(suffix: string): boolean {
  return ['.webm', '.mp4'].includes(suffix.toLowerCase());
}

function isDocument(suffix: string): boolean {
  return ['.txt', '.html'].includes(suffix.toLowerCase());
}

export default function EvidencePage() {
  const [searchParams] = useSearchParams();
  const requestedRun = searchParams.get('run');
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [expandedRun, setExpandedRun] = useState<string | null>(() => requestedRun);
  const [expandedModule, setExpandedModule] = useState<string | null>(null);
  const [documentPreview, setDocumentPreview] = useState<DocumentPreviewState>({
    path: '',
    content: '',
    error: '',
  });
  const loadRuns = useCallback(async (): Promise<RunInfo[]> => {
    const runList = await api.evidence.runs();
    const enriched = await Promise.all(
      runList.map(async (run) => {
        const data = await api.evidence.list(run.run_id);
        const files = data.files || [];
        const modules: Record<string, EvidenceFile[]> = {};

        for (const file of files) {
          const parts = file.relative_path.split('/');
          const moduleName = parts.length >= 2 ? parts[1] : '_root';
          (modules[moduleName] ??= []).push(file);
        }

        return { run_id: run.run_id, files, modules };
      }),
    );
    return enriched.sort((a, b) => b.run_id.localeCompare(a.run_id));
  }, []);
  const { data, error, loading, reload } = useAsyncResource(loadRuns);
  const runs = data ?? [];

  const selectedSuffix = selectedFile
    ? fileSuffix(selectedFile)
    : '';
  const hasSelectedDocument = Boolean(selectedFile && isDocument(selectedSuffix));
  const documentPreviewLoading = hasSelectedDocument && documentPreview.path !== selectedFile;
  const documentPreviewError = documentPreview.path === selectedFile ? documentPreview.error : '';
  const documentPreviewContent = documentPreview.path === selectedFile ? documentPreview.content : '';

  useEffect(() => {
    let active = true;
    if (!selectedFile || !isDocument(selectedSuffix)) {
      return () => {
        active = false;
      };
    }

    api.evidence.content(selectedFile)
      .then((content) => {
        if (active) setDocumentPreview({ path: selectedFile, content, error: '' });
      })
      .catch((previewError: unknown) => {
        if (active) {
          setDocumentPreview({
            path: selectedFile,
            content: '',
            error: getErrorMessage(previewError),
          });
        }
      });

    return () => {
      active = false;
    };
  }, [selectedFile, selectedSuffix]);

  const totalFiles = runs.reduce((sum, r) => sum + r.files.length, 0);
  const totalModules = runs.reduce((sum, r) => sum + Object.keys(r.modules).length, 0);

  if (loading) return <LoadingState label="Cargando evidencias..." />;

  if (error) {
    return (
      <PageState
        title="No se pudieron cargar las evidencias"
        detail={error}
        tone="danger"
        actionLabel="REINTENTAR"
        onAction={reload}
      />
    );
  }

  return (
    <div className="space-y-8">
      <header>
        <h2 className="text-2xl font-bold">Evidencias</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          {runs.length} ejecuciones · {totalModules} módulos · {totalFiles} archivos
        </p>
      </header>

      {runs.length === 0 ? (
        <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-12 text-center">
          <div className="text-3xl opacity-20 mb-3">◉</div>
          <p className="text-[var(--color-text-muted)] text-sm">No hay evidencias generadas aun</p>
          <p className="text-xs text-[var(--color-text-muted)] mt-1">Las evidencias apareceran aqui tras ejecutar pruebas</p>
        </div>
      ) : (
        <div className="flex flex-col gap-4 lg:flex-row">
          <div className="w-full flex-shrink-0 space-y-2 lg:w-72">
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
                      {Object.keys(run.modules).length} módulos · {run.files.length} archivos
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

          <div className="min-w-0 flex-1">
            {selectedFile ? (
              <div className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-mono text-[var(--color-accent)] break-all">{selectedFile}</h4>
                  <button onClick={() => setSelectedFile(null)} className="text-xs text-[var(--color-text-muted)] hover:text-[var(--color-danger)] font-mono">
                    ✕ CERRAR
                  </button>
                </div>
                {isImage(selectedSuffix) && (
                  <img src={api.evidence.fileUrl(selectedFile)} alt="evidence" className="max-w-full rounded border border-[var(--color-border)]" />
                )}
                {isVideo(selectedSuffix) && (
                  <video controls className="max-w-full rounded border border-[var(--color-border)]">
                    <source src={api.evidence.fileUrl(selectedFile)} />
                  </video>
                )}
                {isDocument(selectedSuffix) && documentPreviewLoading && (
                  <LoadingState label="Cargando documento..." />
                )}
                {isDocument(selectedSuffix) && documentPreviewError && (
                  <PageState title="No se pudo abrir el documento" detail={documentPreviewError} tone="danger" />
                )}
                {selectedSuffix === '.html' && !documentPreviewLoading && !documentPreviewError && (
                  <iframe
                    title={`Evidencia ${selectedFile}`}
                    sandbox=""
                    referrerPolicy="no-referrer"
                    srcDoc={documentPreviewContent}
                    className="h-[70vh] w-full rounded border border-[var(--color-border)] bg-white"
                  />
                )}
                {selectedSuffix === '.txt' && !documentPreviewLoading && !documentPreviewError && (
                  <pre className="max-h-[70vh] overflow-auto whitespace-pre-wrap break-words rounded border border-[var(--color-border)] bg-[#090d12] p-4 font-mono text-xs leading-relaxed text-[var(--color-text-secondary)]">
                    {documentPreviewContent || 'El archivo está vacío.'}
                  </pre>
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
