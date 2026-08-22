export type ExecutionOutcome = 'success' | 'warning' | 'failure';

export function executionOutcome(status: string): ExecutionOutcome {
  if (status === 'COMPLETO') return 'success';
  if (status === 'SKIPPED' || status === 'CANCELLED') return 'warning';
  return 'failure';
}
