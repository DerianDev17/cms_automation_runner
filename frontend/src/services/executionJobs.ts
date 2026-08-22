import { api } from './api';
import type { ExecutionJob } from '../types';

const TERMINAL_STATES = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);

interface PollExecutionJobOptions {
  initialJob?: ExecutionJob;
  intervalMs?: number;
  signal?: AbortSignal;
  retryErrors?: boolean;
  onUpdate?: (job: ExecutionJob) => void;
  onError?: (error: unknown) => void;
}

export function isExecutionJobActive(job: ExecutionJob | null): boolean {
  return Boolean(job && !isExecutionJobTerminal(job));
}

export function isExecutionJobTerminal(job: ExecutionJob): boolean {
  return TERMINAL_STATES.has(job.state);
}

function waitForNextPoll(milliseconds: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    let timeoutId = 0;
    const finish = () => {
      window.clearTimeout(timeoutId);
      signal?.removeEventListener('abort', finish);
      resolve();
    };
    if (signal?.aborted) {
      finish();
      return;
    }
    timeoutId = window.setTimeout(finish, milliseconds);
    signal?.addEventListener('abort', finish, { once: true });
  });
}

export async function pollExecutionJob(
  jobId: string,
  options: PollExecutionJobOptions = {},
): Promise<ExecutionJob | null> {
  const intervalMs = options.intervalMs ?? 900;
  let currentJob = options.initialJob ?? null;

  while (!options.signal?.aborted && (!currentJob || isExecutionJobActive(currentJob))) {
    await waitForNextPoll(intervalMs, options.signal);
    if (options.signal?.aborted) return null;

    try {
      currentJob = await api.executions.job(jobId);
      options.onUpdate?.(currentJob);
    } catch (error: unknown) {
      options.onError?.(error);
      if (!options.retryErrors) throw error;
    }
  }

  return currentJob;
}
