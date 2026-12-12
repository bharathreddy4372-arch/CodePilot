"use client";

import React, { useState } from 'react';
import { Folder, FileCode, Plus, Trash2, FileText } from 'lucide-react';
import type { ProjectFile } from '@/lib/types';

interface FileTreeProps {
  files: ProjectFile[];
  activeFilePath: string;
  onSelectFile: (path: string) => void;
  onCreateFile: (path: string) => void;
  onDeleteFile: (path: string) => void;
}

export const FileTree: React.FC<FileTreeProps> = ({
  files,
  activeFilePath,
  onSelectFile,
  onCreateFile,
  onDeleteFile
}) => {
  const [newFileName, setNewFileName] = useState('');
  const [isCreating, setIsCreating] = useState(false);

  const handleAdd = () => {
    if (!newFileName.trim()) return;
    onCreateFile(newFileName.trim());
    setNewFileName('');
    setIsCreating(false);
  };

  const getIcon = (path: string) => {
    if (path.endsWith('.py')) return <FileCode className="w-4 h-4 text-emerald-400" />;
    if (path.endsWith('.js') || path.endsWith('.ts')) return <FileCode className="w-4 h-4 text-yellow-400" />;
    if (path.endsWith('.json')) return <FileCode className="w-4 h-4 text-orange-400" />;
    if (path.endsWith('.md')) return <FileText className="w-4 h-4 text-cyan-400" />;
    if (path.includes('Dockerfile')) return <FileCode className="w-4 h-4 text-purple-400" />;
    return <FileText className="w-4 h-4 text-slate-400" />;
  };

  return (
    <div className="w-64 bg-panelBg border-r border-borderSubtle flex flex-col shrink-0 h-full">
      <div className="px-3 py-2.5 bg-panelHeader border-b border-borderSubtle flex items-center justify-between">
        <span className="text-xs font-mono font-bold tracking-wider text-slate-300 uppercase flex items-center space-x-1.5">
          <Folder className="w-3.5 h-3.5 text-neonCyan" />
          <span>Explorer</span>
        </span>
        <button
          onClick={() => setIsCreating(true)}
          className="p-1 hover:bg-slate-800 rounded text-slate-400 hover:text-neonCyan transition"
          title="New File"
        >
          <Plus className="w-3.5 h-3.5" />
        </button>
      </div>

      {isCreating && (
        <div className="p-2 border-b border-borderSubtle bg-darkBg flex items-center space-x-1">
          <input
            type="text"
            placeholder="e.g. models.py"
            value={newFileName}
            onChange={(e) => setNewFileName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAdd()}
            className="w-full bg-panelBg border border-borderSubtle text-xs text-slate-200 px-2 py-1 rounded focus:outline-none focus:border-neonCyan"
            autoFocus
          />
          <button
            onClick={handleAdd}
            className="bg-neonCyan text-slate-950 font-bold text-[10px] px-2 py-1 rounded hover:bg-cyan-300"
          >
            Add
          </button>
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-2 space-y-0.5 font-mono text-xs">
        {files.map((file) => {
          const isActive = file.path === activeFilePath;
          return (
            <div
              key={file.path}
              onClick={() => onSelectFile(file.path)}
              className={`group flex items-center justify-between px-2 py-1.5 rounded cursor-pointer transition ${
                isActive
                  ? 'bg-cyan-950/60 border border-cyan-500/40 text-neonCyan'
                  : 'text-slate-300 hover:bg-slate-800/60 hover:text-slate-100'
              }`}
            >
              <div className="flex items-center space-x-2 truncate">
                {getIcon(file.path)}
                <span className="truncate">{file.path}</span>
              </div>

              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteFile(file.path);
                }}
                className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-neonRose transition"
                title="Delete file"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};
