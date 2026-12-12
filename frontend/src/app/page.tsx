"use client";

import React, { useState, useEffect, useRef } from 'react';
import dynamic from 'next/dynamic';
import { Header } from '@/components/Header';
import { FileTree } from '@/components/FileTree';
import { TaskPlanner } from '@/components/TaskPlanner';
import { DocumentationView } from '@/components/DocumentationView';
import { GitPanel } from '@/components/GitPanel';
import { SettingsModal } from '@/components/SettingsModal';

// Monaco / xterm.js / React Flow / mermaid all touch browser-only globals (`self`, `window`)
// at module load time, which breaks Next.js's server-side prerender pass. These four are the
// heaviest, most browser-bound views, so they're loaded client-only via next/dynamic instead
// of imported statically.
const CodeEditor = dynamic(() => import('@/components/CodeEditor').then((m) => m.CodeEditor), { ssr: false });
const TerminalView = dynamic(() => import('@/components/TerminalView').then((m) => m.TerminalView), { ssr: false });
const AgentGraph = dynamic(() => import('@/components/AgentGraph').then((m) => m.AgentGraph), { ssr: false });
const ExplainerView = dynamic(() => import('@/components/ExplainerView').then((m) => m.ExplainerView), { ssr: false });
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Code, Terminal, FileText, GitBranch, HelpCircle } from 'lucide-react';
import { api, getWsUrl } from '@/lib/api';
import { normalizeWsLog } from '@/lib/types';
import type { Project, ProjectFile, Template, AgentLog, Execution, Plan, ReviewResult, WsAgentLogData } from '@/lib/types';

export default function WorkbenchPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [currentProjectId, setCurrentProjectId] = useState<string>('');
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [activeFilePath, setActiveFilePath] = useState<string>('main.py');
  const [activeFileContent, setActiveFileContent] = useState<string>('');
  const [activeTab, setActiveTab] = useState<'code' | 'terminal' | 'docs' | 'git' | 'explain'>('code');
  const [showSettingsModal, setShowSettingsModal] = useState<boolean>(false);

  const [currentTaskId, setCurrentTaskId] = useState<string>('');
  const [taskStatus, setTaskStatus] = useState<string>('idle');
  const [currentAgent, setCurrentAgent] = useState<string>('Planner');
  const [attempts, setAttempts] = useState<number>(0);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [reviewData, setReviewData] = useState<ReviewResult | null>(null);
  const [readmeContent, setReadmeContent] = useState<string>('');

  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    fetchProjects();
    fetchTemplates();
  }, []);

  useEffect(() => {
    if (currentProjectId) {
      loadProjectDetail(currentProjectId);
    }
  }, [currentProjectId]);

  // Connect WebSocket and fast polling fallback when task is active
  useEffect(() => {
    if (!currentTaskId) return;

    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(getWsUrl(currentTaskId));
      wsRef.current = ws;

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          const { event: evtType, data } = payload;

          if (evtType === 'agent_log') {
            const normalized = normalizeWsLog(data as WsAgentLogData);
            setLogs((prev) => [...prev, normalized]);
            if (data.agent) setCurrentAgent(data.agent);
            if (data.details && data.agent === 'Planner') setPlan(data.details);
            if (data.details && data.agent === 'Reviewer') setReviewData(data.details);
          } else if (evtType === 'terminal_output') {
            setExecutions((prev) => [...prev, data]);
          } else if (evtType === 'task_status') {
            setTaskStatus(data.status);
            if (data.status === 'completed' || data.status === 'completed_with_warnings' || data.status === 'failed') {
              loadProjectDetail(currentProjectId);
            }
          }
        } catch { /* ignore malformed frame */ }
      };
    } catch { /* WebSocket unavailable — polling fallback below still covers updates */ }

    const pollInterval = setInterval(() => {
      fetchTaskLogs(currentTaskId);
    }, 1500);

    return () => {
      if (ws) ws.close();
      clearInterval(pollInterval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentTaskId, currentProjectId]);

  const fetchProjects = async () => {
    try {
      const data = await api.listProjects();
      setProjects(data);
      if (data.length > 0 && !currentProjectId) {
        setCurrentProjectId(data[0].id);
      }
    } catch (e) {
      console.error('Fetch projects error:', e);
    }
  };

  const fetchTemplates = async () => {
    try {
      setTemplates(await api.listTemplates());
    } catch (e) {
      console.error('Fetch templates error:', e);
    }
  };

  const loadProjectDetail = async (projId: string) => {
    try {
      const data = await api.getProjectDetail(projId);
      setFiles(data.files || []);
      if (data.files && data.files.length > 0) {
        const defaultFile = data.files.find((f) => f.path === 'main.py') || data.files[0];
        setActiveFilePath(defaultFile.path);
        setActiveFileContent(defaultFile.content);

        const readmeFile = data.files.find((f) => f.path === 'README.md');
        if (readmeFile) setReadmeContent(readmeFile.content);
      }

      if (data.tasks && data.tasks.length > 0) {
        const lastTask = data.tasks[0];
        setCurrentTaskId(lastTask.id);
        setTaskStatus(lastTask.status);
        setCurrentAgent(lastTask.current_agent);
        setAttempts(lastTask.attempts);

        fetchTaskLogs(lastTask.id);
      }
    } catch (e) {
      console.error('Load project detail error:', e);
    }
  };

  const fetchTaskLogs = async (taskId: string) => {
    try {
      const data = await api.getTaskDetail(taskId);
      setLogs(data.logs || []);
      setExecutions(data.executions || []);
      if (data.task && data.task.plan_json) {
        try { setPlan(JSON.parse(data.task.plan_json)); } catch { /* not JSON yet */ }
      }
      if (data.task && data.task.review_json) {
        try { setReviewData(JSON.parse(data.task.review_json)); } catch { /* not JSON yet */ }
      }
    } catch (e) {
      console.error('Fetch task logs error:', e);
    }
  };

  const handleSelectProject = (id: string) => setCurrentProjectId(id);

  const handleCreateProject = async (name: string, templateKey?: string) => {
    try {
      const newProj = await api.createProject(name, templateKey);
      setProjects((prev) => [newProj, ...prev]);
      setCurrentProjectId(newProj.id);
    } catch (e) {
      console.error('Create project error:', e);
    }
  };

  const handleSelectFile = (path: string) => {
    setActiveFilePath(path);
    const fileObj = files.find((f) => f.path === path);
    setActiveFileContent(fileObj ? fileObj.content : '');
  };

  const handleSaveFileContent = async (path: string, content: string) => {
    try {
      const updatedFile = await api.saveFile(currentProjectId, path, content);
      setFiles((prev) => {
        const idx = prev.findIndex((f) => f.path === path);
        if (idx >= 0) {
          const next = [...prev];
          next[idx] = updatedFile;
          return next;
        }
        return [...prev, updatedFile];
      });
    } catch (e) {
      console.error('Save file error:', e);
    }
  };

  const handleCreateFile = async (path: string) => {
    await handleSaveFileContent(path, `# New file ${path}\n`);
    handleSelectFile(path);
  };

  const handleDeleteFile = async (path: string) => {
    try {
      await api.deleteFile(currentProjectId, path);
      setFiles((prev) => prev.filter((f) => f.path !== path));
      if (activeFilePath === path) {
        setActiveFilePath('');
        setActiveFileContent('');
      }
    } catch (e) {
      console.error('Delete file error:', e);
    }
  };

  const handleStartTask = async (prompt: string) => {
    try {
      const taskData = await api.startTask(currentProjectId, prompt);
      setCurrentTaskId(taskData.id);
      setTaskStatus('in_progress');
      setCurrentAgent('Planner');
      setLogs([]);
      setExecutions([]);
      setPlan(null);
      setReviewData(null);
    } catch (e) {
      console.error('Start task error:', e);
    }
  };

  const handleExecuteSandboxCommand = async (command: string) => {
    try {
      const execRes = await api.executeSandboxCommand(currentProjectId, command, currentTaskId || undefined);
      setExecutions((prev) => [...prev, execRes]);
    } catch (e) {
      console.error('Execute sandbox command error:', e);
    }
  };

  const handleExportZip = () => {
    if (currentProjectId) {
      window.open(api.exportZipUrl(currentProjectId), '_blank');
    }
  };

  const handleUploadZip = async (file: File) => {
    try {
      const newProj = await api.uploadZip(file);
      setProjects((prev) => [newProj, ...prev]);
      setCurrentProjectId(newProj.id);
    } catch (e) {
      console.error('Upload zip error:', e);
    }
  };

  return (
    <div className="h-screen flex flex-col bg-darkBg text-slate-100 overflow-hidden select-none">
      <Header
        projects={projects}
        currentProjectId={currentProjectId}
        onSelectProject={handleSelectProject}
        onCreateProject={handleCreateProject}
        onExportZip={handleExportZip}
        onUploadZip={handleUploadZip}
        onOpenSettings={() => setShowSettingsModal(true)}
        templates={templates}
        taskStatus={taskStatus}
        currentAgent={currentAgent}
      />

      <AgentGraph
        currentAgent={currentAgent}
        taskStatus={taskStatus}
        attempts={attempts}
        logs={logs}
      />

      <div className="flex-1 flex overflow-hidden">
        <FileTree
          files={files}
          activeFilePath={activeFilePath}
          onSelectFile={handleSelectFile}
          onCreateFile={handleCreateFile}
          onDeleteFile={handleDeleteFile}
        />

        <div className="flex-1 flex flex-col h-full overflow-hidden">
          <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as typeof activeTab)} className="flex-1 flex flex-col overflow-hidden">
            <TabsList className="border-b border-borderSubtle shrink-0">
              <TabsTrigger value="code"><Code className="w-3.5 h-3.5" /><span>Code Canvas</span></TabsTrigger>
              <TabsTrigger value="terminal"><Terminal className="w-3.5 h-3.5" /><span>Sandbox Logs ({executions.length})</span></TabsTrigger>
              <TabsTrigger value="docs"><FileText className="w-3.5 h-3.5" /><span>README & Audit</span></TabsTrigger>
              <TabsTrigger value="git"><GitBranch className="w-3.5 h-3.5 text-neonPurple" /><span>Git Control</span></TabsTrigger>
              <TabsTrigger value="explain"><HelpCircle className="w-3.5 h-3.5 text-neonEmerald" /><span>Architecture Explainer</span></TabsTrigger>
            </TabsList>

            <TabsContent value="code">
              <CodeEditor filePath={activeFilePath} content={activeFileContent} onSaveContent={handleSaveFileContent} />
            </TabsContent>
            <TabsContent value="terminal">
              <TerminalView executions={executions} onExecuteCommand={handleExecuteSandboxCommand} onClearLogs={() => setExecutions([])} />
            </TabsContent>
            <TabsContent value="docs">
              <DocumentationView readmeContent={readmeContent} reviewData={reviewData} />
            </TabsContent>
            <TabsContent value="git">
              <GitPanel projectId={currentProjectId} />
            </TabsContent>
            <TabsContent value="explain">
              <ExplainerView projectId={currentProjectId} />
            </TabsContent>
          </Tabs>
        </div>

        <TaskPlanner
          onStartTask={handleStartTask}
          taskStatus={taskStatus}
          logs={logs}
          plan={plan}
        />
      </div>

      <SettingsModal
        isOpen={showSettingsModal}
        onClose={() => setShowSettingsModal(false)}
      />
    </div>
  );
}
