import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, getErrorMessage } from '../services/api';
import type { ExecutionJob, ExecutionRequest } from '../types';

const TERMINAL_STATES = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);
const POLL_INTERVAL_MS = 900;

function storageKey(moduleCode: string): string {
  return `cms-runner:execution:${moduleCode}`;
}

function isActiveJob(job: ExecutionJob | null): boolean {
  return Boolean(job && !TERMINAL_STATES.has(job.state));
}

export function useExecutionJob(moduleCode: string) {
  const [job, setJob] = useState<ExecutionJob | null>(null);
  const [error, setError] = useState('');
  const [restoring, setRestoring] = useState(() => (
    Boolean(window.sessionStorage.getItem(storageKey(moduleCode)))
  ));

  useEffect(() => {
    let isMounted = true;
    const savedJobId = window.sessionStorage.getItem(storageKey(moduleCode));
    if (!savedJobId) {
      return () => {
        isMounted = false;
      };
    }

    api.executions.job(savedJobId)
      .then((savedJob) => {
        if (!isMounted) return;
        setJob(savedJob);
        if (TERMINAL_STATES.has(savedJob.state)) {
          window.sessionStorage.removeItem(storageKey(moduleCode));
        }
      })
      .catch(() => {
        window.sessionStorage.removeItem(storageKey(moduleCode));
      })
      .finally(() => {
        if (isMounted) setRestoring(false);
      });

    return () => {
      isMounted = false;
    };
  }, [moduleCode]);

  useEffect(() => {
    if (!isActiveJob(job)) return;

    let isMounted = true;
    let timeoutId: number;
    const jobId = job?.job_id;

    const poll = async () => {
      if (!jobId) return;
      try {
        const updatedJob = await api.executions.job(jobId);
        if (!isMounted) return;
        setJob(updatedJob);
        setError('');
        if (TERMINAL_STATES.has(updatedJob.state)) {
          window.sessionStorage.removeItem(storageKey(moduleCode));
        }
      } catch (pollError: unknown) {
        if (!isMounted) return;
        setError(`No se pudo actualizar la ejecución: ${getErrorMessage(pollError)}`);
        timeoutId = window.setTimeout(poll, POLL_INTERVAL_MS);
      }
    };

    timeoutId = window.setTimeout(poll, POLL_INTERVAL_MS);

    return () => {
      isMounted = false;
      window.clearTimeout(timeoutId);
    };
  }, [job, moduleCode]);

  const start = useCallback(async (request: ExecutionRequest) => {
    setError('');
    const createdJob = await api.executions.start(request);
    window.sessionStorage.setItem(storageKey(moduleCode), createdJob.job_id);
    setJob(createdJob);
    return createdJob;
  }, [moduleCode]);

  const cancel = useCallback(async () => {
    if (!job || !isActiveJob(job)) return null;
    setError('');
    const updatedJob = await api.executions.cancel(job.job_id);
    setJob(updatedJob);
    return updatedJob;
  }, [job]);

  const isActive = useMemo(() => isActiveJob(job), [job]);

  return {
    job,
    result: job?.result ?? null,
    error: error || job?.error || '',
    isActive,
    isCancelling: job?.state === 'CANCELLING',
    restoring,
    start,
    cancel,
  };
}
