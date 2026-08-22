import { useCallback, useState } from 'react';
import { Link } from 'react-router-dom';
import { LoadingState, PageState } from '../components/ui/PageState';
import { Icon } from '../components/ui/Icon';
import { useAsyncResource } from '../hooks/useAsyncResource';
import { api } from '../services/api';
import type { ModuleInfo } from '../types';
import { humanizeLabel } from '../utils/text';

function normalizeSearch(value: string): string {
  return value
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .trim()
    .toLowerCase();
}

type AvailabilityFilter = 'all' | 'ready' | 'pending';

const availabilityOptions: { value: AvailabilityFilter; label: string }[] = [
  { value: 'all', label: 'Todos' },
  { value: 'ready', label: 'Automatizados' },
  { value: 'pending', label: 'Pendientes' },
];

function ModuleCard({ module, order }: { module: ModuleInfo; order: number }) {
  const content = (
    <>
      <div className="flex items-start justify-between gap-4">
        <span className={`rounded-md border px-2.5 py-1 text-xs font-mono font-bold tracking-wide ${
          module.implemented
            ? 'border-[var(--color-accent)]/15 bg-[var(--color-accent)]/10 text-[var(--color-accent)]'
            : 'border-[var(--color-border)] bg-[var(--color-bg-tertiary)] text-[var(--color-text-muted)]'
        }`}>
          {module.code}
        </span>
        <span className={`flex items-center gap-1.5 font-mono text-[9px] uppercase tracking-[0.14em] ${module.implemented ? 'text-[var(--color-accent-dim)]' : 'text-[var(--color-text-muted)]'}`}>
          <span
            aria-hidden="true"
            className={`h-1.5 w-1.5 rounded-full ${module.implemented ? 'bg-[var(--color-accent)] shadow-[0_0_8px_rgba(48,224,164,0.6)]' : 'bg-[var(--color-text-muted)]'}`}
          />
          {module.implemented ? 'Listo' : 'Pendiente'}
        </span>
      </div>
      <div className="mt-7 min-h-[4.5rem]">
        <h4 className="text-[15px] font-semibold leading-snug text-[var(--color-text-primary)] transition-colors group-hover:text-white">{humanizeLabel(module.name)}</h4>
        <p className="mt-2 text-[11px] text-[var(--color-text-muted)]">Operación de {humanizeLabel(module.type)}</p>
      </div>
      <div className="mt-5 flex items-center justify-between border-t border-[var(--color-border)]/70 pt-4">
        <span className="font-mono text-[9px] uppercase tracking-[0.13em] text-[var(--color-text-muted)]">
          {module.required_data === 'none' ? 'Sin datos extra' : `Datos · ${humanizeLabel(module.required_data)}`}
        </span>
        <span className={`grid h-8 w-8 place-items-center rounded-full border transition-all ${module.implemented ? 'border-[var(--color-accent)]/20 bg-[var(--color-accent)]/8 text-[var(--color-accent)] group-hover:translate-x-0.5 group-hover:border-[var(--color-accent)]/45' : 'border-[var(--color-border)] text-[var(--color-text-muted)]'}`}>
          {module.implemented ? <Icon name="arrow" className="h-3.5 w-3.5" /> : <Icon name="clock" className="h-3.5 w-3.5" />}
        </span>
      </div>
    </>
  );

  const cardClass = `ui-rise-in group relative min-h-[13.5rem] overflow-hidden rounded-xl border p-5 transition-all duration-300 ${
    module.implemented
      ? 'border-[var(--color-border)] bg-[linear-gradient(145deg,var(--color-bg-secondary),rgba(12,20,27,0.92))] hover:-translate-y-1 hover:border-[var(--color-accent-dim)]/60 hover:shadow-[0_18px_42px_rgba(0,0,0,0.25)] before:absolute before:inset-x-0 before:top-0 before:h-px before:bg-gradient-to-r before:from-transparent before:via-[var(--color-accent)]/35 before:to-transparent before:opacity-0 before:transition-opacity hover:before:opacity-100'
      : 'border-[var(--color-border)]/80 bg-[var(--color-bg-secondary)]/55 opacity-65'
  }`;
  const style = { animationDelay: `${Math.min(order, 8) * 45}ms` };

  if (!module.implemented) {
    return <article className={cardClass} style={style}>{content}</article>;
  }

  return (
    <Link
      to={`/modules/${module.code}`}
      data-testid={`module-card-${module.code}`}
      aria-label={`Abrir ${module.code}: ${module.name}`}
      className={`${cardClass} focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-accent)]`}
      style={style}
    >
      {content}
    </Link>
  );
}

export default function ModulesPage() {
  const [filter, setFilter] = useState('');
  const [availability, setAvailability] = useState<AvailabilityFilter>('all');
  const loadModules = useCallback(() => api.modules.list(), []);
  const { data, error, loading, reload } = useAsyncResource(loadModules);
  const modules = data ?? [];

  const categories = [...new Set(modules.map((m) => m.category))];
  const readyCount = modules.filter((module) => module.implemented).length;
  const pendingCount = modules.length - readyCount;
  const normalizedFilter = normalizeSearch(filter);
  const filtered = modules.filter((module) => {
    const matchesSearch = !normalizedFilter || normalizeSearch(`${module.code} ${module.name} ${module.category} ${module.type}`).includes(normalizedFilter);
    const matchesAvailability = availability === 'all'
      || (availability === 'ready' && module.implemented)
      || (availability === 'pending' && !module.implemented);
    return matchesSearch && matchesAvailability;
  });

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
      <header className="ui-rise-in relative overflow-hidden rounded-2xl border border-[var(--color-border)] bg-[linear-gradient(120deg,rgba(17,24,32,0.98),rgba(10,18,24,0.9))] px-5 py-6 sm:px-7 sm:py-8">
        <div className="pointer-events-none absolute -right-16 -top-24 h-64 w-64 rounded-full border border-[var(--color-accent)]/10" />
        <div className="pointer-events-none absolute right-12 top-6 h-24 w-24 rounded-full bg-[var(--color-accent)]/4 blur-2xl" />
        <div className="relative flex flex-col gap-7 xl:flex-row xl:items-end xl:justify-between">
          <div className="max-w-2xl">
            <div className="mb-3 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.2em] text-[var(--color-accent)]">
              <span className="h-px w-6 bg-[var(--color-accent)]/70" />
              Suite automatizada
            </div>
            <h2 className="text-3xl font-bold tracking-tight text-[var(--color-text-primary)] sm:text-4xl">Catálogo de módulos</h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-[var(--color-text-secondary)]">
              Encuentra una operación, revisa su disponibilidad y entra directamente a ejecutar sus casos de prueba.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-2 sm:min-w-[360px]">
            <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 px-4 py-3">
              <div className="font-mono text-xl font-bold text-[var(--color-text-primary)]">{modules.length.toString().padStart(2, '0')}</div>
              <div className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Total</div>
            </div>
            <div className="rounded-xl border border-[var(--color-accent)]/15 bg-[var(--color-accent)]/6 px-4 py-3">
              <div className="font-mono text-xl font-bold text-[var(--color-accent)]">{readyCount.toString().padStart(2, '0')}</div>
              <div className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Listos</div>
            </div>
            <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 px-4 py-3">
              <div className="font-mono text-xl font-bold text-[var(--color-text-secondary)]">{pendingCount.toString().padStart(2, '0')}</div>
              <div className="mt-1 text-[9px] uppercase tracking-wider text-[var(--color-text-muted)]">Pendientes</div>
            </div>
          </div>
        </div>
      </header>

      <section className="ui-rise-in rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/75 p-3 [animation-delay:80ms] sm:flex sm:items-center sm:justify-between sm:gap-4">
        <div className="relative min-w-0 flex-1 sm:max-w-md">
          <Icon name="search" className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--color-text-muted)]" />
          <label htmlFor="module-filter" className="sr-only">Buscar módulo</label>
          <input
            id="module-filter"
            type="search"
            className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/70 py-2.5 pl-10 pr-3 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-accent)]/45"
            placeholder="Buscar por código, nombre o categoría"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
        </div>
        <div className="mt-3 flex items-center gap-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/45 p-1 sm:mt-0" role="group" aria-label="Filtrar por disponibilidad">
          {availabilityOptions.map((option) => (
            <button
              key={option.value}
              type="button"
              aria-pressed={availability === option.value}
              onClick={() => setAvailability(option.value)}
              className={`flex-1 rounded-md px-3 py-2 text-[11px] font-medium transition-all sm:flex-none ${availability === option.value ? 'bg-[var(--color-bg-tertiary)] text-[var(--color-text-primary)] shadow-[inset_0_0_0_1px_var(--color-border)]' : 'text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]'}`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </section>

      {filtered.length === 0 && (
        <PageState
          title="No hay módulos que coincidan"
          detail={filter.trim() ? `No encontramos resultados para “${filter.trim()}”.` : 'No hay módulos disponibles con este estado.'}
          actionLabel="LIMPIAR FILTROS"
          onAction={() => { setFilter(''); setAvailability('all'); }}
        />
      )}

      {categories.map((cat, categoryIndex) => {
        const catModules = filtered.filter((m) => m.category === cat);
        if (catModules.length === 0) return null;
        return (
          <section key={cat} className="space-y-4">
            <div className="flex items-center gap-4">
              <h3 className="whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--color-text-secondary)]">{humanizeLabel(cat)}</h3>
              <span className="h-px flex-1 bg-[var(--color-border)]/75" />
              <span className="font-mono text-[10px] text-[var(--color-text-muted)]">{catModules.length.toString().padStart(2, '0')}</span>
            </div>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
              {catModules.map((mod, moduleIndex) => (
                <ModuleCard key={mod.code} module={mod} order={(categoryIndex * 2) + moduleIndex} />
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
