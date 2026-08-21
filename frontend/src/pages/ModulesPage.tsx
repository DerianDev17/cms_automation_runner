import { useCallback, useState } from 'react';
import { Link } from 'react-router-dom';
import { LoadingState, PageState } from '../components/ui/PageState';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { ModuleInfo } from '../types';

function normalizeSearch(value: string): string {
  return value
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .trim()
    .toLowerCase();
}

function ModuleCard({ module }: { module: ModuleInfo }) {
  const content = (
    <>
      <div className="mb-2 flex items-center justify-between">
        <span className={`rounded px-2 py-0.5 text-xs font-mono font-bold ${
          module.implemented
            ? 'bg-[var(--color-accent)]/10 text-[var(--color-accent)]'
            : 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'
        }`}>
          {module.code}
        </span>
        <span
          aria-label={module.implemented ? 'Automatizado' : 'No automatizado'}
          className={`h-2 w-2 rounded-full ${
            module.implemented ? 'bg-[var(--color-accent)]' : 'bg-[var(--color-text-muted)]'
          }`}
        />
      </div>
      <h4 className="text-sm font-medium text-[var(--color-text-primary)]">{module.name}</h4>
      <div className="mt-3 flex items-center justify-between border-t border-[var(--color-border)]/70 pt-3">
        <span className="text-[10px] text-[var(--color-text-muted)]">{module.type}</span>
        <span className="text-[10px] font-mono text-[var(--color-accent-dim)] transition-transform group-hover:translate-x-0.5">
          {module.implemented ? 'EJECUTAR CASOS →' : 'NO DISPONIBLE'}
        </span>
      </div>
    </>
  );

  const cardClass = `group rounded-lg border p-4 transition-all ${
    module.implemented
      ? 'border-[var(--color-border)] bg-[var(--color-bg-secondary)] hover:-translate-y-0.5 hover:border-[var(--color-accent-dim)] hover:shadow-[0_10px_30px_rgba(0,229,160,0.06)]'
      : 'border-[var(--color-border)] bg-[var(--color-bg-secondary)] opacity-60'
  }`;

  if (!module.implemented) {
    return <article className={cardClass}>{content}</article>;
  }

  return (
    <Link
      to={`/modules/${module.code}`}
      data-testid={`module-card-${module.code}`}
      aria-label={`Abrir ${module.code}: ${module.name}`}
      className={`${cardClass} focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-accent)]`}
    >
      {content}
    </Link>
  );
}

export default function ModulesPage() {
  const [filter, setFilter] = useState('');
  const loadModules = useCallback(() => api.modules.list(), []);
  const { data, error, loading, reload } = useAsyncResource(loadModules);
  const modules = data ?? [];

  const categories = [...new Set(modules.map((m) => m.category))];
  const normalizedFilter = normalizeSearch(filter);
  const filtered = normalizedFilter
    ? modules.filter((module) =>
        normalizeSearch(`${module.code} ${module.name} ${module.category}`).includes(normalizedFilter),
      )
    : modules;

  if (loading) {
    return <LoadingState label="Cargando catalogo de modulos..." />;
  }

  if (error) {
    return (
      <PageState
        title="No se pudo cargar el catalogo"
        detail={error}
        tone="danger"
        actionLabel="REINTENTAR"
        onAction={reload}
      />
    );
  }

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold">Catalogo de Modulos</h2>
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            {modules.filter((m) => m.implemented).length} de {modules.length} modulos automatizados
          </p>
        </div>
        <div className="w-full sm:w-72">
          <label htmlFor="module-filter" className="sr-only">Buscar modulo</label>
          <input
            id="module-filter"
            type="search"
            className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-bg-secondary)] px-3 py-2.5 text-sm font-mono text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)]"
            placeholder="Buscar codigo, nombre o categoria..."
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
          {normalizedFilter && (
            <p className="mt-1.5 text-right text-[10px] font-mono text-[var(--color-text-muted)]">
              {filtered.length} resultado{filtered.length === 1 ? '' : 's'}
            </p>
          )}
        </div>
      </header>

      {filtered.length === 0 && (
        <PageState
          title="No hay modulos que coincidan"
          detail={`No encontramos resultados para “${filter.trim()}”.`}
          actionLabel="LIMPIAR BUSQUEDA"
          onAction={() => setFilter('')}
        />
      )}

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
                <ModuleCard key={mod.code} module={mod} />
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
