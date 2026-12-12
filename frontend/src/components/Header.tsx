"use client";

import React, { useState } from 'react';
import { Cpu, Download, Plus, Layers, Sparkles, Settings } from 'lucide-react';
import type { Project, Template } from '@/lib/types';

interface HeaderProps {
  projects: Project[];
  currentProjectId: string;
  onSelectProject: (id: string) => void;
  onCreateProject: (name: string, templateKey?: string) => void;
  onExportZip: () => void;
  onUploadZip: (file: File) => void;
  onOpenSettings: () => void;
  templates: Template[];
  taskStatus: string;
  currentAgent: string;
}

export const Header: React.FC<HeaderProps> = ({
  projects,
  currentProjectId,
  onSelectProject,
  onCreateProject,
  onExportZip,
  onUploadZip,
  onOpenSettings,
  templates,
  taskStatus,
  currentAgent
}) => {
  const [showModal, setShowModal] = useState(false);
  const [newProjName, setNewProjName] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState('');

  const handleZipFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      onUploadZip(e.target.files[0]);
    }
  };

  const currentProject = projects.find(p => p.id === currentProjectId);

  const handleCreate = () => {
    if (!newProjName.trim()) return;
    onCreateProject(newProjName, selectedTemplate || undefined);
    setNewProjName('');
    setSelectedTemplate('');
    setShowModal(false);
  };

  return (
    <header className="h-14 bg-panelHeader border-b border-borderSubtle px-4 flex items-center justify-between shrink-0">
      {/* Brand & Project Selector */}
      <div className="flex items-center space-x-4">
        <div className="flex items-center space-x-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-500 via-purple-600 to-emerald-400 p-0.5 glow-cyan">
            <div className="w-full h-full bg-darkBg rounded-[7px] flex items-center justify-center">
              <Cpu className="w-4 h-4 text-neonCyan animate-pulse" />
            </div>
          </div>
          <div>
            <div className="flex items-center space-x-1.5">
              <span className="font-bold text-base tracking-wide bg-gradient-to-r from-cyan-400 via-purple-300 to-emerald-400 bg-clip-text text-transparent">
                CodePilot
              </span>
              <span className="text-[10px] font-mono uppercase tracking-widest bg-cyan-950 text-neonCyan px-1.5 py-0.5 rounded border border-cyan-500/30">
                AI Agent
              </span>
            </div>
          </div>
        </div>

        <div className="h-5 w-px bg-borderSubtle" />

        {/* Project Selector Dropdown */}
        <div className="flex items-center space-x-2">
          <Layers className="w-4 h-4 text-slate-400" />
          <select
            value={currentProjectId}
            onChange={(e) => onSelectProject(e.target.value)}
            className="bg-panelBg border border-borderSubtle text-slate-200 text-xs rounded-md px-3 py-1.5 focus:outline-none focus:border-neonCyan font-mono"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.language})
              </option>
            ))}
          </select>

          <button
            onClick={() => setShowModal(true)}
            className="flex items-center space-x-1 bg-cyan-950/60 hover:bg-cyan-900/80 text-neonCyan text-xs px-2.5 py-1.5 rounded-md border border-cyan-500/30 transition"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Repo</span>
          </button>
        </div>
      </div>

      {/* Active Agent Status Indicator */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2 bg-darkBg px-3 py-1 rounded-full border border-borderSubtle text-xs">
          <div className={`w-2 h-2 rounded-full ${taskStatus === 'in_progress' ? 'bg-neonCyan animate-ping' : 'bg-neonEmerald'}`} />
          <span className="text-slate-400 font-mono">Agent:</span>
          <span className="text-neonCyan font-semibold font-mono">{currentAgent || 'Idle'}</span>
        </div>

        <label
          className="flex items-center space-x-1.5 bg-cyan-950/60 hover:bg-cyan-900/80 text-neonCyan text-xs px-3 py-1.5 rounded-md border border-cyan-500/30 transition cursor-pointer"
          title="Upload project.zip repo"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>Upload Zip</span>
          <input
            type="file"
            accept=".zip"
            onChange={handleZipFileChange}
            className="hidden"
          />
        </label>

        <button
          onClick={onExportZip}
          className="flex items-center space-x-1.5 bg-panelBg hover:bg-slate-800 text-slate-200 text-xs px-3 py-1.5 rounded-md border border-borderSubtle transition"
          title="Export Project Zip"
        >
          <Download className="w-3.5 h-3.5 text-slate-400" />
          <span>Export Zip</span>
        </button>

        <button
          onClick={onOpenSettings}
          className="p-1.5 bg-panelBg hover:bg-slate-800 text-slate-400 hover:text-neonCyan rounded-md border border-borderSubtle transition"
          title="Configure LLM & Sandbox"
        >
          <Settings className="w-4 h-4" />
        </button>
      </div>

      {/* New Project Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-panelBg border border-borderSubtle rounded-xl w-full max-w-md p-6 space-y-4 shadow-2xl">
            <div className="flex items-center space-x-2 text-neonCyan">
              <Sparkles className="w-5 h-5" />
              <h3 className="font-bold text-lg text-slate-100">Create New Project Repo</h3>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-mono text-slate-400 mb-1">Project Name</label>
                <input
                  type="text"
                  placeholder="e.g., Todo FastAPI Microservice"
                  value={newProjName}
                  onChange={(e) => setNewProjName(e.target.value)}
                  className="w-full bg-darkBg border border-borderSubtle text-slate-200 text-sm rounded-lg px-3 py-2 focus:outline-none focus:border-neonCyan"
                />
              </div>

              <div>
                <label className="block text-xs font-mono text-slate-400 mb-1">Select Starter Template</label>
                <div className="space-y-2">
                  <div
                    onClick={() => setSelectedTemplate('')}
                    className={`p-2.5 rounded-lg border text-xs cursor-pointer transition ${selectedTemplate === '' ? 'border-neonCyan bg-cyan-950/20' : 'border-borderSubtle bg-darkBg'}`}
                  >
                    <div className="font-bold text-slate-200">Empty Workspace</div>
                    <div className="text-slate-400 text-[11px]">Start with a blank Python main.py file</div>
                  </div>

                  {templates.map((t) => (
                    <div
                      key={t.key}
                      onClick={() => setSelectedTemplate(t.key)}
                      className={`p-2.5 rounded-lg border text-xs cursor-pointer transition ${selectedTemplate === t.key ? 'border-neonCyan bg-cyan-950/20' : 'border-borderSubtle bg-darkBg'}`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-200">{t.name}</span>
                        <span className="text-[10px] font-mono text-neonPurple bg-purple-950/60 px-1.5 py-0.5 rounded border border-purple-500/30">
                          {t.framework}
                        </span>
                      </div>
                      <div className="text-slate-400 text-[11px] mt-1">{t.description}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end space-x-2 pt-2">
              <button
                onClick={() => setShowModal(false)}
                className="px-4 py-2 text-xs text-slate-400 hover:text-slate-200"
              >
                Cancel
              </button>
              <button
                onClick={handleCreate}
                className="px-4 py-2 text-xs font-semibold bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 text-slate-950 rounded-lg shadow glow-cyan"
              >
                Create Project
              </button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
};
