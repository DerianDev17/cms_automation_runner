import { useCallback, useEffect, useState } from 'react';
import { api } from '../services/api';

export type ApiConnectionState = 'checking' | 'online' | 'offline' | 'locked';

export interface ApiHealthState {
  connection: ApiConnectionState;
  version: string;
  environment: string;
  authRequired: boolean;
  refresh: () => void;
  logout: () => Promise<void>;
}

const HEALTH_CHECK_INTERVAL_MS = 30_000;

export function useApiHealth(): ApiHealthState {
  const [connection, setConnection] = useState<ApiConnectionState>('checking');
  const [version, setVersion] = useState('');
  const [environment, setEnvironment] = useState('');
  const [authRequired, setAuthRequired] = useState(false);
  const [refreshToken, setRefreshToken] = useState(0);

  const refresh = useCallback(() => {
    setConnection('checking');
    setRefreshToken((token) => token + 1);
  }, []);
  const logout = useCallback(async () => {
    await api.auth.deleteSession();
    setConnection('locked');
    setRefreshToken((token) => token + 1);
  }, []);

  useEffect(() => {
    let active = true;

    const checkHealth = async () => {
      try {
        const health = await api.health();
        if (!active) return;
        setConnection(
          health.status !== 'ok'
            ? 'offline'
            : health.auth_required && !health.authenticated
              ? 'locked'
              : 'online',
        );
        setVersion(health.version);
        setEnvironment(health.environment);
        setAuthRequired(health.auth_required);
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

  return { connection, version, environment, authRequired, refresh, logout };
}
