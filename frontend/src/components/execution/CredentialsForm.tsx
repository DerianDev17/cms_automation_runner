import { useId } from 'react';
import type { Credentials } from '../../types';
import { EXECUTION_INPUT_CLASS } from './executionForm';

interface CredentialsFormProps {
  value: Credentials;
  onChange: (credentials: Credentials) => void;
  className?: string;
  surface?: 'primary' | 'tertiary';
}

export function CredentialsForm({
  value,
  onChange,
  className = 'grid-cols-1 sm:grid-cols-2',
  surface = 'primary',
}: CredentialsFormProps) {
  const formId = useId();
  const inputClass = `${EXECUTION_INPUT_CLASS} ${
    surface === 'tertiary' ? 'bg-[var(--color-bg-tertiary)]' : ''
  }`;
  const update = (field: keyof Credentials, fieldValue: string) => {
    onChange({ ...value, [field]: fieldValue });
  };

  return (
    <div className={`grid gap-3 ${className}`}>
      <label htmlFor={`${formId}-username`} className="space-y-1.5">
        <span className="block text-[11px] text-[var(--color-text-secondary)]">Usuario</span>
        <input
          id={`${formId}-username`}
          className={inputClass}
          value={value.username}
          onChange={(event) => update('username', event.target.value)}
          placeholder="usuario CMS"
          autoComplete="username"
          required
        />
      </label>
      <label htmlFor={`${formId}-password`} className="space-y-1.5">
        <span className="block text-[11px] text-[var(--color-text-secondary)]">Clave</span>
        <input
          id={`${formId}-password`}
          className={inputClass}
          type="password"
          value={value.password}
          onChange={(event) => update('password', event.target.value)}
          placeholder="••••••••"
          autoComplete="current-password"
          required
        />
      </label>
      <label htmlFor={`${formId}-office`} className="space-y-1.5">
        <span className="block text-[11px] text-[var(--color-text-secondary)]">Oficina</span>
        <input
          id={`${formId}-office`}
          className={inputClass}
          value={value.office}
          onChange={(event) => update('office', event.target.value)}
          placeholder="0001"
          inputMode="numeric"
          required
        />
      </label>
      <label htmlFor={`${formId}-base-url`} className="space-y-1.5">
        <span className="block text-[11px] text-[var(--color-text-secondary)]">URL CMS</span>
        <input
          id={`${formId}-base-url`}
          className={inputClass}
          type="url"
          value={value.base_url}
          onChange={(event) => update('base_url', event.target.value)}
          placeholder="https://cms..."
          autoComplete="url"
        />
      </label>
    </div>
  );
}
