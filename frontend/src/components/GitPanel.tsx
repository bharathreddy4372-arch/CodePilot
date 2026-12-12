"use client";

import React, { useState, useEffect } from 'react';
import { GitBranch, GitCommit, GitPullRequest, RefreshCw, Check, Clock } from 'lucide-react';
import { api } from '@/lib/api';
import type { GitCommit as GitCommitEntry } from '@/lib/types';

interface GitPanelProps {
  projectId: string;
}

export const GitPanel: React.FC<GitPanelProps> = ({ projectId }) => {
  const [gitStatus, setGitStatus] = useState<string>('');
  const [commits, setCommits] = useState<GitCommitEntry[]>([]);
  const [commitMsg, setCommitMsg] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [successMsg, setSuccessMsg] = useState<string>('');

  useEffect(() => {
    if (projectId) {
      fetchGitData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  const fetchGitData = async () => {
    setLoading(true);
    try {
      const [sData, lData] = await Promise.all([
        api.gitStatus(projectId),
        api.gitLog(projectId),
      ]);
      setGitStatus(sData.stdout || sData.stderr || 'Clean working tree');
      setCommits(lData || []);
    } catch (e) {
      console.error("Fetch git data error:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleCommit = async () => {
    if (!commitMsg.trim()) return;
    try {
      await api.gitCommit(projectId, commitMsg.trim());
      setCommitMsg('');
      setSuccessMsg('Changes committed successfully!');
      setTimeout(() => setSuccessMsg(''), 3000);
      fetchGitData();
    } catch (e) {
      console.error("Git commit error:", e);
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-[#050914] overflow-y-auto p-6 space-y-6">
      {/* Header Bar */}
      <div className="flex items-center justify-between bg-panelBg border border-borderSubtle p-4 rounded-xl shadow-lg">
        <div className="flex items-center space-x-3">
          <GitBranch className="w-6 h-6 text-neonCyan" />
          <div>
            <h3 className="font-bold text-sm font-mono text-slate-100">Git Source Control & Repository History</h3>
            <p className="text-xs text-slate-400">Autonomous staging, branch commits, and diff tracking</p>
          </div>
        </div>

        <button
          onClick={fetchGitData}
          className="p-2 bg-darkBg hover:bg-slate-800 border border-borderSubtle rounded-lg text-slate-300 transition"
          title="Refresh Git Status"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-neonCyan' : ''}`} />
        </button>
      </div>

      {/* Commit Box */}
      <div className="bg-panelBg border border-borderSubtle rounded-xl p-5 space-y-3 shadow-lg">
        <h4 className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-1.5">
          <GitCommit className="w-4 h-4 text-neonPurple" />
          <span>Create Git Commit</span>
        </h4>

        <div className="flex space-x-2">
          <input
            type="text"
            placeholder="Commit message (e.g. feat: Add FastAPI JWT authentication endpoints)..."
            value={commitMsg}
            onChange={(e) => setCommitMsg(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleCommit()}
            className="flex-1 bg-darkBg border border-borderSubtle text-xs text-slate-200 px-3 py-2 rounded-lg focus:outline-none focus:border-neonCyan font-mono"
          />
          <button
            onClick={handleCommit}
            className="flex items-center space-x-1.5 bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-500 hover:to-cyan-400 text-slate-950 font-bold text-xs px-4 py-2 rounded-lg shadow glow-purple"
          >
            <Check className="w-3.5 h-3.5" />
            <span>Commit All</span>
          </button>
        </div>

        {successMsg && (
          <div className="text-xs font-mono text-neonEmerald flex items-center space-x-1">
            <Check className="w-3.5 h-3.5" />
            <span>{successMsg}</span>
          </div>
        )}
      </div>

      {/* Working Tree Status & Log Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Working Tree Status */}
        <div className="bg-panelBg border border-borderSubtle rounded-xl p-5 space-y-3 shadow-lg">
          <h4 className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-1.5">
            <GitPullRequest className="w-4 h-4 text-neonCyan" />
            <span>Working Tree Status (`git status`)</span>
          </h4>
          <pre className="bg-darkBg border border-borderSubtle text-neonCyan font-mono text-xs p-3.5 rounded-lg whitespace-pre-wrap">
            {gitStatus || 'Clean working tree. No uncommitted changes.'}
          </pre>
        </div>

        {/* Commit Log History */}
        <div className="bg-panelBg border border-borderSubtle rounded-xl p-5 space-y-3 shadow-lg">
          <h4 className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-1.5">
            <Clock className="w-4 h-4 text-neonEmerald" />
            <span>Commit History (`git log`)</span>
          </h4>

          <div className="space-y-2 max-h-60 overflow-y-auto pr-1 font-mono text-xs">
            {commits.length === 0 ? (
              <div className="text-slate-500 italic">No git commits recorded yet.</div>
            ) : (
              commits.map((c, idx) => (
                <div key={idx} className="bg-darkBg border border-borderSubtle p-2.5 rounded-lg flex flex-col space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-neonPurple font-bold">[{c.hash}]</span>
                    <span className="text-slate-500 text-[10px]">{c.date}</span>
                  </div>
                  <div className="text-slate-200 font-sans text-xs">{c.message}</div>
                  <div className="text-[10px] text-slate-500 font-mono">By: {c.author}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
