import { useEffect, useState } from 'react';
import { api } from '../services/api';
import type { ModuleInfo } from '../types';

export default function ModulesPage() {
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [filter, setFilter] = useState<string>('');

  useEffect(() => {
    api.modules.list().then(setModules);
  }, []);

  const categories = [...new Set(modules.map((m) => m.category))];
  const filtered = filter
    ? modules.filter((m) => m.code.toLowerCase().includes(filter.toLowerCase()) || m.name.toLowerCase().includes(filter.toLowerCase()))
    : modules;

  return (
    <div className="space-y-8">
      <header className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Catalogo de Modulos</h2>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            {modules.filter((m) => m.implemented).length} de {modules.length} modulos automatizados
          </p>
        </div>
        <input
          className="bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md px-3 py-2 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] w-64 font-mono"
          placeholder="Buscar modulo..."
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </header>

      {categories.map((cat) => {
        const catModules = filtered.filter((m) => m.category === cat);
        if (catModules.length === 0) return null;
        return (
          <section key={cat}>
            <h3 className="text-sm font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3">
              {cat}
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
              {catModules.map((mod) => (
                <div
                  key={mod.code}
                  className={`border rounded-lg p-4 transition-all ${
                    mod.implemented
                      ? 'bg-[var(--color-bg-secondary)] border-[var(--color-border)] hover:border-[var(--color-accent-dim)]'
                      : 'bg-[var(--color-bg-secondary)] border-[var(--color-border)] opacity-60'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className={`text-xs font-mono font-bold px-2 py-0.5 rounded ${
                      mod.implemented
                        ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]'
                        : 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'
                    }`}>
                      {mod.code}
                    </span>
                    <span className={`w-2 h-2 rounded-full ${
                      mod.implemented ? 'bg-[var(--color-accent)]' : 'bg-[var(--color-text-muted)]'
                    }`} />
                  </div>
                  <h4 className="text-sm font-medium text-[var(--color-text-primary)]">{mod.name}</h4>
                  <span className="text-[10px] text-[var(--color-text-muted)] mt-1 block">{mod.type}</span>
                </div>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
