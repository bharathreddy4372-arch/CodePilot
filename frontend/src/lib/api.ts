import type {
  Project, ProjectFile, Task, AgentLog, Execution, Template, SandboxStatus, GitCommit, ExplainResult,
} from './types';

async function jsonFetch<T>(input: string, init?: RequestInit): Promise<T> {
  const res = await fetch(input, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
  });
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    throw new Error(`${init?.method || 'GET'} ${input} failed (${res.status}): ${body.slice(0, 300)}`);
  }
  return res.json();
}

export const api = {
  listProjects: () => jsonFetch<Project[]>('/api/projects'),
  listTemplates: () => jsonFetch<Template[]>('/api/templates'),

  getProjectDetail: (projectId: string) =>
    jsonFetch<{ project: Project; files: ProjectFile[]; tasks: Task[]; tree: any[] }>(`/api/projects/${projectId}`),

  createProject: (name: string, templateKey?: string) =>
    jsonFetch<Project>('/api/projects', {
      method: 'POST',
      body: JSON.stringify({ name, template_key: templateKey }),
    }),

  saveFile: (projectId: string, path: string, content: string) =>
    jsonFetch<ProjectFile>(`/api/projects/${projectId}/files`, {
      method: 'POST',
      body: JSON.stringify({ path, content }),
    }),

  deleteFile: (projectId: string, path: string) =>
    fetch(`/api/projects/${projectId}/files?path=${encodeURIComponent(path)}`, { method: 'DELETE' }),

  startTask: (projectId: string, prompt: string) =>
    jsonFetch<Task>('/api/tasks', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, prompt }),
    }),

  getTaskDetail: (taskId: string) =>
    jsonFetch<{ task: Task; logs: AgentLog[]; executions: Execution[] }>(`/api/tasks/${taskId}`),

  executeSandboxCommand: (projectId: string, command: string, taskId?: string) =>
    jsonFetch<Execution>('/api/sandbox/execute', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, task_id: taskId, command }),
    }),

  uploadZip: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return fetch('/api/projects/upload-zip', { method: 'POST', body: formData }).then((res) => {
      if (!res.ok) throw new Error(`Upload failed (${res.status})`);
      return res.json() as Promise<Project>;
    });
  },

  exportZipUrl: (projectId: string) => `/api/projects/${projectId}/export`,

  explainProject: (projectId: string) => jsonFetch<ExplainResult>(`/api/projects/${projectId}/explain`),

  gitStatus: (projectId: string) => jsonFetch<{ stdout?: string; stderr?: string }>(`/api/projects/${projectId}/git/status`),
  gitLog: (projectId: string) => jsonFetch<GitCommit[]>(`/api/projects/${projectId}/git/log`),
  gitCommit: (projectId: string, message: string) =>
    jsonFetch<{ stdout?: string; stderr?: string }>(`/api/projects/${projectId}/git/commit`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    }),

  getSettings: () => jsonFetch<{ provider: string; api_key_masked: string; model: string }>('/api/settings'),
  updateSettings: (provider: string, apiKey: string, model: string) =>
    jsonFetch<{ message: string; provider: string; model: string; api_key_configured: boolean }>('/api/settings', {
      method: 'POST',
      body: JSON.stringify({ provider, api_key: apiKey, model }),
    }),

  getSandboxStatus: () => jsonFetch<SandboxStatus>('/api/sandbox/status'),
};

export function getWsUrl(taskId: string): string {
  const base = process.env.NEXT_PUBLIC_WS_URL || `ws://${typeof window !== 'undefined' ? window.location.hostname : 'localhost'}:8000`;
  return `${base}/ws/tasks/${taskId}`;
}
