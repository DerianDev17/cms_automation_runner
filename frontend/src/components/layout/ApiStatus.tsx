import type { ApiConnectionState } from '../../hooks/useApiHealth';

interface ApiStatusProps {
  connection: ApiConnectionState;
  onRetry?: () => void;
}

const STATUS_COPY: Record<ApiConnectionState, string> = {
  checking: 'Verificando API',
  online: 'API conectada',
  offline: 'API sin conexion',
  locked: 'Acceso requerido',
  not_ready: 'Runner no listo',
};

const STATUS_COLOR: Record<ApiConnectionState, string> = {
  checking: 'bg-[var(--color-warning)] animate-pulse',
  online: 'bg-[var(--color-accent)] shadow-[0_0_10px_rgba(48,224,164,0.55)]',
  offline: 'bg-[var(--color-danger)]',
  locked: 'bg-[var(--color-warning)]',
  not_ready: 'bg-[var(--color-warning)]',
};

export default function ApiStatus({ connection, onRetry }: ApiStatusProps) {
  const content = (
    <>
      <span className={`h-1.5 w-1.5 rounded-full ${STATUS_COLOR[connection]}`} />
      <span>{STATUS_COPY[connection]}</span>
    </>
  );

  if ((connection === 'offline' || connection === 'not_ready') && onRetry) {
    return (
      <button
        type="button"
        onClick={onRetry}
        className="flex items-center gap-2 text-xs text-[var(--color-danger)] transition-colors hover:text-[var(--color-text-primary)]"
        aria-label={`${STATUS_COPY[connection]}. Reintentar`}
      >
        {content}
      </button>
    );
  }

  return (
    <div
      className="flex items-center gap-2 text-xs text-[var(--color-text-muted)]"
      role="status"
      aria-live="polite"
    >
      {content}
    </div>
  );
}
