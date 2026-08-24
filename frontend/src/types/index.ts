export interface ModuleInfo {
  code: string;
  name: string;
  type: string;
  implemented: boolean;
  category: string;
  required_data: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
  auth_required: boolean;
  authenticated: boolean;
}

export interface RunnerSessionResponse {
  authenticated: boolean;
  auth_required?: boolean;
}

export interface ReadinessResponse {
  status: 'ready' | 'not_ready';
  checks: Record<string, boolean>;
}

export interface FlowInfo {
  id: string;
  name: string;
  description: string;
  icon: string;
  steps: FlowStep[];
}

export interface FlowStep {
  code: string;
  name: string;
  order: number;
}

export interface ExecutionResult {
  run_id: string;
  module_code: string;
  status: string;
  returncode?: number;
  stdout?: string;
  stderr?: string;
  evidence_path?: string;
  timestamp?: string;
  error?: string;
  case_id?: string;
}

export type ExecutionJobState =
  | 'QUEUED'
  | 'RUNNING'
  | 'CANCELLING'
  | 'COMPLETED'
  | 'FAILED'
  | 'CANCELLED';

export interface ExecutionJob {
  job_id: string;
  state: ExecutionJobState;
  module_code: string;
  case_id?: string;
  created_at: string;
  started_at?: string;
  finished_at?: string;
  result?: ExecutionResult;
  error?: string;
}

export interface EvidenceFile {
  name: string;
  relative_path: string;
  size: number;
  suffix: string;
}

export interface DataModule {
  module: string;
  columns: string[];
  rows: Record<string, string>[];
}

export interface Credentials {
  username: string;
  password: string;
  office: string;
  base_url: string;
}

export interface ExecutionRequest {
  module_code: string;
  credentials: Credentials;
  case_id?: string;
  test_cards?: string;
  test_accounts?: string;
  test_clients?: string;
}

export interface ModuleCaseInfo {
  case_id: string;
  name: string;
  line_number: number;
}

export interface ModuleCasesResponse {
  module_code: string;
  total: number;
  cases: ModuleCaseInfo[];
}

export interface EvidenceRun {
  run_id: string;
  has_summary: boolean;
}

export interface EvidenceList {
  run_id: string;
  files: EvidenceFile[];
}

export interface ValidationInfo {
  code: string;
  name: string;
  description: string;
  steps: string[];
  expected_result: string;
}

export interface DataUploadResponse {
  message: string;
  path: string;
}

export interface ParsedStep {
  action: string;
  selector: string | null;
  target: string | null;
  value: string | null;
  frame_name: string | null;
  retry_on_blur: boolean;
  wait_after_ms: number;
  description: string;
}

export interface ParseStepsResponse {
  module_code: string;
  steps: ParsedStep[];
}

export interface StepExecutionItem {
  step: number;
  status: string;
  action: string;
  selector?: string | null;
  target?: string | null;
  screenshot?: string;
  error?: string;
  reason?: string;
}

export interface StepExecutionResponse {
  status: string;
  run_id?: string;
  evidence_path?: string;
  results: StepExecutionItem[];
  stdout?: string;
  stderr?: string;
  reason?: string;
}

export interface TestDataInput {
  cards?: string;
  accounts?: string;
  clients?: string;
}

export interface TestDataUploadResponse {
  filename: string;
  columns: string[];
  total_rows: number;
  cards: string[];
  accounts: string[];
  clients: string[];
  preview: Record<string, string>[];
}

export interface ExcelPreviewCase {
  identifier: string;
  module: string;
  name: string;
  description: string;
  implemented: boolean;
  reason: string;
}

export interface ExcelPreviewResponse {
  total: number;
  automated: number;
  cases: ExcelPreviewCase[];
}

export type AutomationStepSource = 'deterministic' | 'catalog' | 'semantic' | 'learned' | 'manual' | 'unknown';

export interface AutomationPlanStep extends ParsedStep {
  index: number;
  confidence: number;
  source: AutomationStepSource;
  requires_review: boolean;
  warning?: string;
}

export interface AutomationPlanResponse {
  module_code: string;
  steps: AutomationPlanStep[];
  ready_to_execute: boolean;
  review_count: number;
}

export interface AutomationFeedbackResponse {
  rule_id: string;
  approvals: number;
  rejections: number;
  active: boolean;
  message: string;
}

export interface AutomationLearningStats {
  total_rules: number;
  active_rules: number;
  approvals: number;
  rejections: number;
}
