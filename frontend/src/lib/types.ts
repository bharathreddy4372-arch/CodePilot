export interface Project {
  id: string;
  name: string;
  description?: string | null;
  language: string;
  framework: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectFile {
  id: string;
  project_id: string;
  path: string;
  content: string;
  language: string;
  version: number;
  updated_at: string;
}

export interface Task {
  id: string;
  project_id: string;
  prompt: string;
  status: 'pending' | 'in_progress' | 'completed' | 'completed_with_warnings' | 'failed';
  current_agent: string;
  attempts: number;
  plan_json?: string | null;
  review_json?: string | null;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}

// Canonical log shape (matches the REST /api/tasks/{id} response). The WebSocket "agent_log"
// event uses a different field set ({agent, details, ...}) — normalizeWsLog() below converts
// it to this shape so every consumer (AgentGraph, TaskPlanner) only ever has to deal with one.
export interface AgentLog {
  id: string;
  task_id: string;
  agent_name: string;
  level: 'info' | 'warning' | 'error' | 'success';
  message: string;
  details_json?: string | null;
  details?: any;
  created_at: string;
}

export interface Execution {
  id?: string;
  command: string;
  stdout: string;
  stderr: string;
  exit_code: number;
  execution_time_ms: number;
  created_at?: string;
}

export interface PlanStep {
  step_number: number;
  agent: string;
  action: string;
  details: string;
  file_target?: string | null;
  command_target?: string | null;
}

export interface Plan {
  summary: string;
  steps: PlanStep[];
}

export interface ReviewResult {
  score: number;
  status: 'APPROVED' | 'NEEDS_REVISION';
  security_issues: string[];
  recommendations: string[];
  audit_summary: string;
}

export interface Template {
  key: string;
  name: string;
  description: string;
  language: string;
  framework: string;
}

export interface SandboxStatus {
  docker_available: boolean;
  mode: string;
  docker_version: string;
  active_containers: number;
  cpu_limit: number;
  memory_limit: string;
  timeout_seconds: number;
  workspaces_dir: string;
  allowed_commands: string[];
  supported_languages: string[];
}

export interface GitCommit {
  hash: string;
  author: string;
  date: string;
  message: string;
}

export interface ExplainResult {
  diagram_mermaid: string;
  explanation_markdown: string;
  summary: string;
}

// Raw shape of a WebSocket "agent_log" event's data payload (see backend/agents/orchestrator.py
// AgentOrchestrator._log_agent / _emit_event).
export interface WsAgentLogData {
  task_id: string;
  agent: string;
  level: string;
  message: string;
  details?: any;
}

export function normalizeWsLog(data: WsAgentLogData): AgentLog {
  return {
    id: `ws_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    task_id: data.task_id,
    agent_name: data.agent,
    level: (data.level as AgentLog['level']) || 'info',
    message: data.message,
    details: data.details,
    created_at: new Date().toISOString(),
  };
}
