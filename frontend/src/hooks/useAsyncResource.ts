import { useCallback, useEffect, useState } from 'react';
import { getErrorMessage } from '../services/api';

interface AsyncResource<T> {
  data: T | null;
  error: string;
  loading: boolean;
  reload: () => void;
}

export function useAsyncResource<T>(loader: () => Promise<T>): AsyncResource<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [requestVersion, setRequestVersion] = useState(0);

  useEffect(() => {
    let active = true;

    loader()
      .then((value) => {
        if (!active) return;
        setData(value);
        setError('');
      })
      .catch((loadError: unknown) => {
        if (!active) return;
        setError(getErrorMessage(loadError));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [loader, requestVersion]);

  const reload = useCallback(() => {
    setLoading(true);
    setError('');
    setRequestVersion((version) => version + 1);
  }, []);

  return { data, error, loading, reload };
}
