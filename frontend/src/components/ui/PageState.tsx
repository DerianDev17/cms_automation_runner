type StateTone = 'neutral' | 'danger' | 'warning';

interface PageStateProps {
  title: string;
  detail?: string;
  tone?: StateTone;
  actionLabel?: string;
  onAction?: () => void;
}

const TONE_CLASS: Record<StateTone, string> = {
  neutral: 'border-[var(--color-border)] text-[var(--color-text-secondary)]',
  danger: 'border-[var(--color-danger)]/40 text-[var(--color-danger)]',
  warning: 'border-[var(--color-warning)]/40 text-[var(--color-warning)]',
};

export function PageState({
  title,
  detail,
  tone = 'neutral',
  actionLabel,
  onAction,
}: PageStateProps) {
  return (
    <div
      role={tone === 'danger' ? 'alert' : 'status'}
      className={`rounded-xl border bg-[var(--color-bg-secondary)]/80 px-6 py-10 text-center ${TONE_CLASS[tone]}`}
    >
      <p className="font-mono text-sm font-semibold">{title}</p>
      {detail && (
        <p className="mx-auto mt-2 max-w-xl text-xs leading-relaxed text-[var(--color-text-muted)]">
          {detail}
        </p>
      )}
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 rounded-md border border-current px-4 py-2 text-xs font-mono transition-colors hover:bg-white/5"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function LoadingState({ label = 'Cargando datos...' }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-64 items-center justify-center rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-secondary)]/50"
    >
      <div className="flex items-center gap-3 font-mono text-sm text-[var(--color-accent)]">
        <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-[var(--color-accent)]" />
        {label}
      </div>
    </div>
  );
}
