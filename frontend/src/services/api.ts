const BASE = '';

async function get<T>(url: string): Promise<T> {
  const res = await fetch(`${BASE}${url}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function post<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function uploadFile<T>(url: string, file: File): Promise<T> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${BASE}${url}`, { method: 'POST', body: form });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  modules: {
    list: (category?: string) => get<any[]>(`/api/modules${category ? `?category=${encodeURIComponent(category)}` : ''}`),
    get: (code: string) => get<any>(`/api/modules/${code}`),
  },
  flows: {
    list: () => get<any[]>('/api/flows'),
    get: (id: string) => get<any>(`/api/flows/${id}`),
  },
  executions: {
    history: (limit = 20) => get<any[]>(`/api/executions/history?limit=${limit}`),
    run: (data: { module_code: string; test_path: string; credentials: any; test_cards?: string; test_accounts?: string; test_clients?: string }) => post<any>('/api/executions/run', data),
    runBatch: (modules: any[]) => post<any>('/api/executions/run-batch', modules),
  },
  evidence: {
    runs: () => get<any[]>('/api/evidence/runs'),
    list: (runId: string) => get<any>(`/api/evidence/${runId}`),
    fileUrl: (path: string) => `${BASE}/api/evidence/file/${path}`,
  },
  data: {
    modules: () => get<string[]>('/api/data/modules'),
    get: (module: string) => get<any>(`/api/data/${module}`),
    upload: (module: string, file: File) => uploadFile<any>(`/api/data/upload/${module}`, file),
  },
  steps: {
    parse: (data: { description: string; module_code: string }) => post<any>('/api/steps/parse', data),
    execute: (data: { steps: any[]; module_code: string; credentials: any; test_data?: any }) => post<any>('/api/steps/execute', data),
  },
};
