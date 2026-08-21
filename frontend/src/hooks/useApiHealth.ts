import { useCallback, useEffect, useState } from 'react';
import { api } from '../services/api';

export type ApiConnectionState = 'checking' | 'online' | 'offline';

export interface ApiHealthState {
  connection: ApiConnectionState;
  version: string;
  refresh: () => void;
}

const HEALTH_CHECK_INTERVAL_MS = 30_000;

export function useApiHealth(): ApiHealthState {
  const [connection, setConnection] = useState<ApiConnectionState>('checking');
  const [version, setVersion] = useState('');
  const [refreshToken, setRefreshToken] = useState(0);

  const refresh = useCallback(() => setRefreshToken((token) => token + 1), []);

  useEffect(() => {
    let active = true;

    const checkHealth = async () => {
      try {
        const health = await api.health();
        if (!active) return;
        setConnection(health.status === 'ok' ? 'online' : 'offline');
        setVersion(health.version);
      } catch {
        if (!active) return;
        setConnection('offline');
        setVersion('');
      }
    };

    void checkHealth();
    const interval = window.setInterval(checkHealth, HEALTH_CHECK_INTERVAL_MS);
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [refreshToken]);

  return { connection, version, refresh };
}
