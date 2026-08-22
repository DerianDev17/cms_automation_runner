import { useState, type FormEvent } from 'react';
import { api, getErrorMessage } from '../../services/api';

interface RunnerAccessPageProps {
  checking?: boolean;
  onAuthenticated: () => void;
}

export default function RunnerAccessPage({
  checking = false,
  onAuthenticated,
}: RunnerAccessPageProps) {
  const [token, setToken] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token.trim()) return;
    setSubmitting(true);
    setError('');
    try {
      await api.auth.createSession(token.trim());
      setToken('');
      onAuthenticated();
    } catch (submitError: unknown) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden px-5 py-10">
      <div className="absolute left-[8%] top-[12%] h-56 w-56 rounded-full border border-[var(--color-accent)]/8" />
      <div className="absolute bottom-[8%] right-[9%] h-72 w-72 rounded-full border border-[var(--color-info)]/7" />
      <div className="absolute inset-y-0 left-1/2 w-px -skew-x-12 bg-gradient-to-b from-transparent via-[var(--color-accent)]/8 to-transparent" />

      <section className="ui-rise-in relative w-full max-w-md overflow-hidden rounded-2xl border border-[var(--color-border)] bg-[#0c131a]/95 shadow-[0_28px_90px_rgba(0,0,0,0.45)] backdrop-blur-xl">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[var(--color-accent)] to-transparent" />
        <div className="border-b border-[var(--color-border)] px-7 py-6">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="grid h-11 w-11 place-items-center rounded-xl border border-[var(--color-accent)]/30 bg-[var(--color-accent)]/8 font-mono text-sm font-bold text-[var(--color-accent)]">
                CM
              </div>
              <div>
                <p className="font-mono text-xs font-bold uppercase tracking-[0.22em]">CMS Runner</p>
                <p className="mt-1 text-[9px] uppercase tracking-[0.2em] text-[var(--color-text-muted)]">Production gate</p>
              </div>
            </div>
            <span className={`h-2 w-2 rounded-full ${checking ? 'animate-pulse bg-[var(--color-warning)]' : 'bg-[var(--color-danger)] shadow-[0_0_12px_rgba(255,107,107,0.45)]'}`} />
          </div>
        </div>

        <div className="px-7 py-7">
          <div className="mb-7 flex items-start gap-4">
            <div className="mt-0.5 grid h-9 w-9 flex-none place-items-center rounded-full border border-[var(--color-info)]/25 bg-[var(--color-info)]/7 text-[var(--color-info)]">
              <span aria-hidden="true" className="font-mono text-sm">//</span>
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">
                {checking ? 'Verificando el entorno' : 'Control de acceso activo'}
              </h1>
              <p className="mt-2 text-sm leading-relaxed text-[var(--color-text-secondary)]">
                {checking
                  ? 'Estamos validando la conexión y la política de seguridad del runner.'
                  : 'Ingresa el token configurado por el responsable del entorno para habilitar automatizaciones y evidencias.'}
              </p>
            </div>
          </div>

          {checking ? (
            <div className="h-1 overflow-hidden rounded-full bg-[var(--color-bg-tertiary)]" role="status" aria-label="Verificando acceso">
              <div className="h-full w-1/3 animate-pulse rounded-full bg-[var(--color-warning)]" />
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              <label htmlFor="runner-access-token" className="block space-y-2">
                <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-[var(--color-text-muted)]">Token del runner</span>
                <input
                  id="runner-access-token"
                  type="password"
                  value={token}
                  onChange={(event) => setToken(event.target.value)}
                  autoComplete="current-password"
                  autoFocus
                  placeholder="••••••••••••••••"
                  className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-primary)]/80 px-4 py-3 font-mono text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)]/60 transition-colors hover:border-[var(--color-info)]/35 focus:border-[var(--color-accent)]"
                />
              </label>

              {error && (
                <div role="alert" className="rounded-lg border border-[var(--color-danger)]/35 bg-[var(--color-danger)]/6 px-4 py-3 text-xs text-[var(--color-danger)]">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={!token.trim() || submitting}
                className="w-full rounded-lg bg-[var(--color-accent)] px-4 py-3.5 font-mono text-xs font-bold text-[var(--color-bg-primary)] transition-all hover:bg-[#49edb6] hover:shadow-[0_0_28px_rgba(48,224,164,0.18)] disabled:cursor-not-allowed disabled:opacity-40"
              >
                {submitting ? 'VALIDANDO CREDENCIAL...' : 'HABILITAR CONSOLA'}
              </button>
            </form>
          )}

          <p className="mt-6 border-t border-[var(--color-border)] pt-5 text-[10px] leading-relaxed text-[var(--color-text-muted)]">
            El token se intercambia por una sesión protegida y no queda disponible para el código de la interfaz.
          </p>
        </div>
      </section>
    </main>
  );
}
