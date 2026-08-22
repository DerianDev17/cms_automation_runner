import type { Credentials } from '../../types';

export const DEFAULT_CREDENTIALS: Credentials = {
  username: '',
  password: '',
  office: '0001',
  base_url: '',
};

export function executionCredentialsError(credentials: Credentials): string | null {
  const missing = [
    ['usuario', credentials.username],
    ['clave', credentials.password],
    ['oficina', credentials.office],
  ].filter(([, value]) => !value.trim()).map(([label]) => label);

  return missing.length > 0
    ? `Completa las credenciales obligatorias: ${missing.join(', ')}`
    : null;
}

export const EXECUTION_INPUT_CLASS =
  'w-full rounded-md border border-[var(--color-border)] bg-[var(--color-bg-primary)] px-3 py-2.5 text-sm font-mono text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-accent-dim)] focus:outline-none focus:ring-1 focus:ring-[var(--color-accent-dim)]';
