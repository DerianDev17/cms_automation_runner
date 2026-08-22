import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, getErrorMessage } from '../services/api';
import { isExecutionJobActive, pollExecutionJob } from '../services/executionJobs';
import type { ExecutionJob, ExecutionRequest } from '../types';

const TERMINAL_STATES = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);

function storageKey(moduleCode: string): string {
  return `cms-runner:execution:${moduleCode}`;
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
    if (!job || !isExecutionJobActive(job)) return;

    const abortController = new AbortController();
    void pollExecutionJob(job.job_id, {
      initialJob: job,
      signal: abortController.signal,
      retryErrors: true,
      onUpdate: (updatedJob) => {
        setJob(updatedJob);
        setError('');
        if (TERMINAL_STATES.has(updatedJob.state)) {
          window.sessionStorage.removeItem(storageKey(moduleCode));
        }
      },
      onError: (pollError) => {
        setError(`No se pudo actualizar la ejecución: ${getErrorMessage(pollError)}`);
      },
    });

    return () => {
      abortController.abort();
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
    if (!job || !isExecutionJobActive(job)) return null;
    setError('');
    const updatedJob = await api.executions.cancel(job.job_id);
    setJob(updatedJob);
    return updatedJob;
  }, [job]);

  const isActive = useMemo(() => isExecutionJobActive(job), [job]);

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
