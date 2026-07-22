import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import type { FlowInfo, ModuleInfo } from '../types';

const flowIcons: Record<string, string> = {
  id_card: '◈',
  layers: '◉',
  settings: '◎',
  'file-text': '◫',
  activity: '◇',
};

export default function Dashboard() {
  const navigate = useNavigate();
  const [flows, setFlows] = useState<FlowInfo[]>([]);
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.flows.list(), api.modules.list()])
      .then(([f, m]) => {
        setFlows(f);
        setModules(m);
      })
      .finally(() => setLoading(false));
  }, []);

  const implementedCount = modules.filter((m) => m.implemented).length;
  const totalCount = modules.length;

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-pulse text-[var(--color-accent)] text-lg font-mono">Cargando...</div>
      </div>
    );
  }

  return (
    <div className="space-y-10">
      <header>
        <h2 className="text-2xl font-bold text-[var(--color-text-primary)] tracking-tight">
          CMS Automation Runner
        </h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          Panel de control para ejecucion de pruebas automatizadas del Card Management System
        </p>
      </header>

      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-3 flex gap-4">
          <div className="flex-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">Modulos</div>
            <div className="text-3xl font-bold text-[var(--color-accent)] font-mono">{implementedCount}/{totalCount}</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">implementados</div>
          </div>
          <div className="flex-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">Flujos</div>
            <div className="text-3xl font-bold text-[var(--color-info)] font-mono">{flows.length}</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">procesos de negocio</div>
          </div>
          <div className="flex-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg p-5">
            <div className="text-xs text-[var(--color-text-muted)] uppercase tracking-wider mb-1">API</div>
            <div className="text-3xl font-bold text-[var(--color-accent)] font-mono">v2.0</div>
            <div className="text-xs text-[var(--color-text-secondary)] mt-1">REST + WebSocket</div>
          </div>
        </div>
      </div>

      <section>
        <h3 className="text-lg font-semibold text-[var(--color-text-primary)] mb-4 flex items-center gap-2">
          <span className="text-[var(--color-accent)]">·</span> Procesos
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {flows.map((flow) => (
            <button
              key={flow.id}
              onClick={() => navigate(`/flows/${flow.id}`)}
              className="text-left bg-[var(--color-bg-secondary)] border border-[var(--color-border)] hover:border-[var(--color-accent-dim)] rounded-lg p-5 transition-all duration-200 hover:shadow-[0_0_20px_rgba(0,229,160,0.05)] group"
            >
              <div className="flex items-start justify-between mb-3">
                <span className="text-2xl">{flowIcons[flow.icon] || '◆'}</span>
                <span className="text-[10px] text-[var(--color-text-muted)] font-mono group-hover:text-[var(--color-accent-dim)] transition-colors">
                  {flow.steps.length} pasos
                </span>
              </div>
              <h4 className="text-sm font-semibold text-[var(--color-text-primary)] group-hover:text-[var(--color-accent)] transition-colors">
                {flow.name}
              </h4>
              <p className="text-xs text-[var(--color-text-secondary)] mt-1.5 leading-relaxed">
                {flow.description}
              </p>
              <div className="mt-3 flex flex-wrap gap-1">
                {flow.steps.slice(0, 4).map((s) => (
                  <span key={s.code} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)] font-mono">
                    {s.code}
                  </span>
                ))}
                {flow.steps.length > 4 && (
                  <span className="text-[10px] px-1.5 py-0.5 text-[var(--color-text-muted)]">
                    +{flow.steps.length - 4}
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
