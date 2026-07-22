export interface ModuleInfo {
  code: string;
  name: string;
  type: string;
  implemented: boolean;
  category: string;
  required_data: string;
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
