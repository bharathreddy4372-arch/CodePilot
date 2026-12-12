"use client";

import React, { useEffect, useRef, useState } from 'react';
import { Terminal as XTerm } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import { Terminal as TerminalIcon, Play, Trash2 } from 'lucide-react';
import type { Execution } from '@/lib/types';
import '@xterm/xterm/css/xterm.css';

interface TerminalViewProps {
  executions: Execution[];
  onExecuteCommand: (command: string) => void;
  onClearLogs: () => void;
}

export const TerminalView: React.FC<TerminalViewProps> = ({
  executions,
  onExecuteCommand,
  onClearLogs
}) => {
  const [cmdInput, setCmdInput] = useState('');
  const [termReady, setTermReady] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const termRef = useRef<XTerm | null>(null);
  const fitAddonRef = useRef<FitAddon | null>(null);

  // Create the terminal exactly once per mount. Note this intentionally does NOT try to
  // incrementally track "already written" executions across remounts (React StrictMode
  // double-invokes effects in dev, which disposes and recreates the xterm instance — a
  // ref-based write-counter that survives that cycle ends up out of sync with whichever
  // instance is actually live). Instead the effect below always fully re-renders from
  // `executions` on every change, which is correct regardless of how many times this
  // effect itself has mounted/unmounted.
  useEffect(() => {
    if (!containerRef.current) return;

    const term = new XTerm({
      convertEol: true,
      fontFamily: "'Fira Code', 'JetBrains Mono', Consolas, monospace",
      fontSize: 12,
      theme: {
        background: '#050811',
        foreground: '#e2e8f0',
        cursor: '#00f0ff',
      },
      disableStdin: true,
    });
    const fitAddon = new FitAddon();
    term.loadAddon(fitAddon);
    term.open(containerRef.current);
    fitAddon.fit();

    termRef.current = term;
    fitAddonRef.current = fitAddon;
    setTermReady(true);

    const resizeObserver = new ResizeObserver(() => {
      try { fitAddon.fit(); } catch { /* container not visible yet */ }
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      term.dispose();
      termRef.current = null;
      setTermReady(false);
    };
  }, []);

  // Fully re-render the buffer from `executions` on every change (stdout default color,
  // stderr red). Simpler and StrictMode-safe compared to incremental appends; execution
  // counts are small enough that a full rewrite is cheap.
  useEffect(() => {
    const term = termRef.current;
    if (!term) return;
    term.reset();
    if (executions.length === 0) {
      term.writeln('\x1b[90mDocker / Sandbox live terminal — waiting for command execution...\x1b[0m');
      return;
    }
    executions.forEach((exec) => {
      const exitColor = exec.exit_code === 0 ? '\x1b[32m' : '\x1b[31m';
      term.writeln(`\x1b[36m\x1b[1m$ ${exec.command}\x1b[0m  ${exitColor}[exit ${exec.exit_code}]\x1b[0m  \x1b[90m${exec.execution_time_ms}ms\x1b[0m`);
      if (exec.stdout) term.write(exec.stdout);
      if (exec.stderr) term.write(`\x1b[31m${exec.stderr}\x1b[0m`);
      term.writeln('');
    });
  }, [executions, termReady]);

  const handleRun = () => {
    if (!cmdInput.trim()) return;
    onExecuteCommand(cmdInput.trim());
    setCmdInput('');
  };

  return (
    <div className="flex-1 flex flex-col bg-[#050811] h-full">
      <div className="h-10 bg-panelHeader border-b border-borderSubtle px-4 flex items-center justify-between shrink-0">
        <div className="flex items-center space-x-2">
          <TerminalIcon className="w-4 h-4 text-neonCyan" />
          <span className="font-mono text-xs font-semibold text-slate-200 uppercase tracking-wider">
            Docker / Sandbox Live Terminal
          </span>
        </div>

        <button
          onClick={onClearLogs}
          className="p-1 hover:bg-slate-800 text-slate-400 hover:text-neonRose rounded transition"
          title="Clear Console Output"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>

      <div ref={containerRef} className="flex-1 overflow-hidden px-2 py-1" />

      <div className="p-2.5 bg-panelHeader border-t border-borderSubtle flex items-center space-x-2">
        <span className="font-mono text-neonCyan font-bold text-sm">$</span>
        <input
          type="text"
          placeholder="Execute sandbox command (e.g. pytest, python main.py, pip install fastapi)..."
          value={cmdInput}
          onChange={(e) => setCmdInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleRun()}
          className="flex-1 bg-darkBg border border-borderSubtle text-slate-200 font-mono text-xs px-3 py-2 rounded focus:outline-none focus:border-neonCyan"
        />
        <button
          onClick={handleRun}
          className="flex items-center space-x-1 bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 text-slate-950 font-bold text-xs px-4 py-2 rounded transition shadow glow-cyan"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          <span>Run</span>
        </button>
      </div>
    </div>
  );
};
