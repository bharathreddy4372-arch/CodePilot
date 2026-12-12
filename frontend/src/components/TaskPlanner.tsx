"use client";

import React, { useState } from 'react';
import { Sparkles, CheckSquare, Bot, RefreshCw } from 'lucide-react';
import type { AgentLog, Plan } from '@/lib/types';

interface TaskPlannerProps {
  onStartTask: (prompt: string) => void;
  taskStatus: string;
  logs: AgentLog[];
  plan: Plan | null;
}

const PROMPT_TEMPLATES = [
  "Build a Todo API using FastAPI with JWT Authentication, SQLite database, unit tests, and Docker container.",
  "Create an Express.js Todo REST microservice with Jest tests and Dockerfile setup.",
  "Build a Python data processing pipeline CLI app with pytest verification suite."
];

export const TaskPlanner: React.FC<TaskPlannerProps> = ({
  onStartTask,
  taskStatus,
  logs,
  plan
}) => {
  const [prompt, setPrompt] = useState('');

  const handleSubmit = () => {
    if (!prompt.trim()) return;
    onStartTask(prompt.trim());
  };

  return (
    <div className="w-80 bg-panelBg border-l border-borderSubtle flex flex-col shrink-0 h-full">
      {/* Header */}
      <div className="px-4 py-3 bg-panelHeader border-b border-borderSubtle flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Bot className="w-4 h-4 text-neonCyan" />
          <span className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider">
            Autonomous Task Agent
          </span>
        </div>
      </div>

      {/* Task Prompt Input Box */}
      <div className="p-3 border-b border-borderSubtle space-y-2 bg-darkBg/60">
        <label className="block text-[11px] font-mono text-slate-400">Natural Language Requirement</label>
        <textarea
          rows={3}
          placeholder="Describe your software requirement... (e.g. Build Todo API with FastAPI & JWT auth)"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          className="w-full bg-panelBg border border-borderSubtle text-xs text-slate-200 p-2.5 rounded-lg focus:outline-none focus:border-neonCyan font-sans resize-none"
        />

        <div className="space-y-1">
          <span className="text-[10px] font-mono text-slate-500 block">Suggested Prompts:</span>
          {PROMPT_TEMPLATES.map((tmpl, idx) => (
            <button
              key={idx}
              onClick={() => setPrompt(tmpl)}
              className="w-full text-left text-[11px] text-slate-400 hover:text-neonCyan truncate bg-panelHeader/40 hover:bg-cyan-950/40 p-1.5 rounded border border-borderSubtle/50 transition"
            >
              🚀 {tmpl}
            </button>
          ))}
        </div>

        <button
          onClick={handleSubmit}
          disabled={taskStatus === 'in_progress'}
          className="w-full flex items-center justify-center space-x-2 bg-gradient-to-r from-cyan-500 via-purple-600 to-emerald-500 hover:from-cyan-400 hover:to-emerald-400 text-slate-950 font-bold text-xs py-2 rounded-lg transition shadow glow-cyan disabled:opacity-50"
        >
          {taskStatus === 'in_progress' ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Agents Working...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-3.5 h-3.5" />
              <span>Launch Autonomous Engineering</span>
            </>
          )}
        </button>
      </div>

      {/* Task Execution Roadmap Plan & Realtime Logs */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4 font-mono text-xs">
        {/* Roadmap Plan Steps */}
        {plan && plan.steps && (
          <div className="space-y-2 border-b border-borderSubtle pb-3">
            <h4 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider flex items-center space-x-1.5">
              <CheckSquare className="w-3.5 h-3.5 text-neonCyan" />
              <span>Planner Roadmap</span>
            </h4>
            <div className="space-y-1.5">
              {plan.steps.map((step: any) => (
                <div key={step.step_number} className="bg-darkBg p-2 rounded border border-borderSubtle space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-neonCyan">Step {step.step_number}: {step.agent}</span>
                    <span className="text-[10px] text-slate-500">{step.action}</span>
                  </div>
                  <div className="text-[11px] text-slate-400 font-sans">{step.details}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Real-time Agent Log Stream */}
        <div className="space-y-2">
          <h4 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider flex items-center space-x-1.5">
            <Bot className="w-3.5 h-3.5 text-neonPurple" />
            <span>Agent Thought Stream</span>
          </h4>

          {logs.length === 0 ? (
            <div className="text-slate-600 italic">No agent logs recorded yet.</div>
          ) : (
            logs.map((log, idx: number) => {
              const isError = log.level === 'error' || log.level === 'warning';
              const isSuccess = log.level === 'success';

              return (
                <div
                  key={idx}
                  className={`p-2 rounded border text-[11px] font-sans space-y-1 ${
                    isError
                      ? 'bg-rose-950/30 border-rose-900/50 text-rose-300'
                      : isSuccess
                      ? 'bg-emerald-950/30 border-emerald-900/50 text-emerald-300'
                      : 'bg-darkBg border-borderSubtle text-slate-300'
                  }`}
                >
                  <div className="flex items-center justify-between font-mono text-[10px]">
                    <span className="font-bold text-neonCyan">[{log.agent_name}]</span>
                    <span className="text-slate-500">{new Date(log.created_at || Date.now()).toLocaleTimeString()}</span>
                  </div>
                  <p>{log.message}</p>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};
