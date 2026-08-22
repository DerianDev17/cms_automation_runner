import type {
  AutomationFeedbackResponse,
  AutomationLearningStats,
  AutomationPlanResponse,
  Credentials,
  DataModule,
  DataUploadResponse,
  EvidenceList,
  EvidenceRun,
  ExcelPreviewResponse,
  ExecutionJob,
  ExecutionRequest,
  ExecutionResult,
  FlowInfo,
  HealthResponse,
  ModuleCasesResponse,
  ModuleInfo,
  ParsedStep,
  ParseStepsResponse,
  ReadinessResponse,
  RunnerSessionResponse,
  StepExecutionResponse,
  TestDataInput,
  TestDataUploadResponse,
  ValidationInfo,
} from '../types';

const BASE = '';

function apiErrorMessage(body: unknown, status: number): string {
  if (
    typeof body === 'object' &&
    body !== null &&
    'detail' in body &&
    typeof body.detail === 'string'
  ) {
    return body.detail;
  }
  if (
    typeof body === 'object' &&
    body !== null &&
    'detail' in body &&
    Array.isArray(body.detail)
  ) {
    const firstMessage = body.detail.find((item) => (
      typeof item === 'object' && item !== null && 'msg' in item && typeof item.msg === 'string'
    ));
    if (firstMessage && typeof firstMessage === 'object' && 'msg' in firstMessage) {
      return String(firstMessage.msg).replace(/^Value error,\s*/i, '');
    }
  }
  return status === 401 ? 'Acceso no autorizado' : `API error: ${status}`;
}

async function parseResponse<T>(response: Response): Promise<T> {
  const responseText = await response.text();
  let body: unknown = null;
  if (responseText) {
    try {
      body = JSON.parse(responseText);
    } catch {
      if (!response.ok) throw new Error(`API error: ${response.status}`);
      throw new Error('La API devolvió una respuesta no válida');
    }
  }
  if (!response.ok) throw new Error(apiErrorMessage(body, response.status));
  return body as T;
}

async function get<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`, { credentials: 'same-origin' });
  return parseResponse<T>(response);
}

async function getText(url: string): Promise<string> {
  const response = await fetch(`${BASE}${url}`, { credentials: 'same-origin' });
  const responseText = await response.text();
  if (!response.ok) {
    let body: unknown = null;
    try {
      body = JSON.parse(responseText);
    } catch {
      // El mensaje generico conserva el codigo HTTP si la respuesta no es JSON.
    }
    throw new Error(apiErrorMessage(body, response.status));
  }
  return responseText;
}

async function post<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(`${BASE}${url}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    credentials: 'same-origin',
  });
  return parseResponse<T>(response);
}

async function remove<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`, { method: 'DELETE', credentials: 'same-origin' });
  return parseResponse<T>(response);
}

async function uploadFile<T>(url: string, file: File, fieldName = 'file'): Promise<T> {
  const form = new FormData();
  form.append(fieldName, file);
  const response = await fetch(`${BASE}${url}`, { method: 'POST', body: form, credentials: 'same-origin' });
  return parseResponse<T>(response);
}

export function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Error inesperado';
}

export const api = {
  health: () => get<HealthResponse>('/health'),
  readiness: () => get<ReadinessResponse>('/health/ready'),
  auth: {
    createSession: (token: string) => post<RunnerSessionResponse>('/auth/session', { token }),
    deleteSession: () => remove<RunnerSessionResponse>('/auth/session'),
  },
  modules: {
    list: (category?: string) => get<ModuleInfo[]>(`/api/modules${category ? `?category=${encodeURIComponent(category)}` : ''}`),
    get: (code: string) => get<ModuleInfo>(`/api/modules/${encodeURIComponent(code)}`),
    cases: (code: string) => get<ModuleCasesResponse>(`/api/modules/${encodeURIComponent(code)}/cases`),
  },
  flows: {
    list: () => get<FlowInfo[]>('/api/flows'),
    get: (id: string) => get<FlowInfo>(`/api/flows/${id}`),
  },
  executions: {
    history: (limit = 20) => get<ExecutionResult[]>(`/api/executions/history?limit=${limit}`),
    start: (data: ExecutionRequest) => post<ExecutionJob>('/api/executions/jobs', data),
    job: (jobId: string) => get<ExecutionJob>(`/api/executions/jobs/${encodeURIComponent(jobId)}`),
    cancel: (jobId: string) => remove<ExecutionJob>(`/api/executions/jobs/${encodeURIComponent(jobId)}`),
  },
  evidence: {
    runs: () => get<EvidenceRun[]>('/api/evidence/runs'),
    list: (runId: string) => get<EvidenceList>(`/api/evidence/${encodeURIComponent(runId)}`),
    fileUrl: (path: string) => `${BASE}/api/evidence/file/${path.split('/').map(encodeURIComponent).join('/')}`,
    content: (path: string) => getText(`/api/evidence/file/${path.split('/').map(encodeURIComponent).join('/')}`),
  },
  validations: {
    list: () => get<ValidationInfo[]>('/api/validations'),
  },
  data: {
    modules: () => get<string[]>('/api/data/modules'),
    get: (module: string) => get<DataModule>(`/api/data/${encodeURIComponent(module)}`),
    upload: (module: string, file: File) => uploadFile<DataUploadResponse>(`/api/data/upload/${encodeURIComponent(module)}`, file),
  },
  steps: {
    parse: (data: { description: string; module_code: string }) => post<ParseStepsResponse>('/api/steps/parse', data),
    execute: (data: { steps: ParsedStep[]; module_code: string; credentials: Credentials; test_data?: TestDataInput }) => post<StepExecutionResponse>('/api/steps/execute', data),
  },
  excel: {
    preview: (file: File) => uploadFile<ExcelPreviewResponse>('/api/excel/preview', file, 'excel_file'),
  },
  testData: {
    parse: (file: File) => uploadFile<TestDataUploadResponse>('/api/testdata/parse', file, 'excel_file'),
  },
  assistant: {
    plan: (data: { description: string; module_code: string }) =>
      post<AutomationPlanResponse>('/api/assistant/plan', data),
    feedback: (data: {
      module_code: string;
      description: string;
      action: string;
      selector: string;
      approved: boolean;
      note?: string;
    }) => post<AutomationFeedbackResponse>('/api/assistant/feedback', data),
    stats: () => get<AutomationLearningStats>('/api/assistant/stats'),
  },
};
