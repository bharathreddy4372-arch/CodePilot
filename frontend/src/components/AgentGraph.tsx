"use client";

import React, { useMemo } from 'react';
import {
  ReactFlow, Background, Handle, Position, type Node, type Edge, type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Cpu, Code, Terminal, Bug, Package, CheckCircle2, ShieldCheck, FileText, Activity } from 'lucide-react';
import type { AgentLog } from '@/lib/types';

interface AgentGraphProps {
  currentAgent: string;
  taskStatus: string;
  attempts: number;
  logs: AgentLog[];
}

// The 8 named pipeline agents from the spec, in execution order (Dependency sits inside the
// Debugger's self-correction loop but is its own agent — the old version omitted it entirely).
const AGENTS = [
  { name: 'Planner', label: 'Task Planner', icon: Cpu, desc: 'Decomposes Prompt' },
  { name: 'Coder', label: 'Coding Agent', icon: Code, desc: 'Generates Multi-Files' },
  { name: 'Execution', label: 'Sandbox Runner', icon: Terminal, desc: 'Per-Language Docker Run' },
  { name: 'Debugger', label: 'Error Fixer', icon: Bug, desc: 'Traceback Repair Loop' },
  { name: 'Dependency', label: 'Dependency Agent', icon: Package, desc: 'Installs Missing Packages' },
  { name: 'Tester', label: 'Testing Agent', icon: CheckCircle2, desc: 'Generates & Runs Tests' },
  { name: 'Reviewer', label: 'Code Auditor', icon: ShieldCheck, desc: 'Security Audit & Score' },
  { name: 'Documentation', label: 'Docs Agent', icon: FileText, desc: 'Creates README' },
];

function AgentNode({ data }: NodeProps) {
  const { label, desc, Icon, statusClass, isActive } = data as any;
  return (
    <div className={`w-40 p-2.5 rounded-lg border flex flex-col justify-between transition ${statusClass}`}>
      <Handle type="target" position={Position.Left} className="!bg-borderSubtle !border-none !w-1.5 !h-1.5" />
      <div className="flex items-center justify-between mb-1">
        <Icon className={`w-4 h-4 ${isActive ? 'text-neonCyan animate-spin' : 'text-slate-400'}`} />
      </div>
      <div>
        <div className="font-bold text-xs truncate">{label}</div>
        <div className="text-[10px] text-slate-400 truncate mt-0.5">{desc}</div>
      </div>
      <Handle type="source" position={Position.Right} className="!bg-borderSubtle !border-none !w-1.5 !h-1.5" />
    </div>
  );
}

const nodeTypes = { agent: AgentNode };

export const AgentGraph: React.FC<AgentGraphProps> = ({
  currentAgent,
  taskStatus,
  attempts,
  logs
}) => {
  const getStatusClass = (agentName: string) => {
    if (currentAgent === agentName) {
      return 'border-neonCyan bg-cyan-950/80 text-neonCyan glow-cyan';
    }
    const completedAgents = logs.map((l) => l.agent_name);
    if (completedAgents.includes(agentName)) {
      return 'border-emerald-500/60 bg-emerald-950/30 text-emerald-400';
    }
    return 'border-borderSubtle bg-panelHeader/40 text-slate-500';
  };

  const nodes: Node[] = useMemo(
    () =>
      AGENTS.map((agent, idx) => ({
        id: agent.name,
        type: 'agent',
        position: { x: idx * 180, y: 0 },
        // Explicit width/height avoids a React Flow v12 race where it reads
        // `node.measured.dimensions` before the DOM has been measured — without these, nodes
        // that change on every render (as these do, via currentAgent/logs) can hit that
        // undefined access. See https://reactflow.dev/api-reference/types/node#width-height.
        width: 160,
        height: 64,
        data: {
          label: agent.label,
          desc: agent.desc,
          Icon: agent.icon,
          statusClass: getStatusClass(agent.name),
          isActive: currentAgent === agent.name,
        },
        draggable: false,
        selectable: false,
      })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [currentAgent, logs]
  );

  const edges: Edge[] = useMemo(
    () =>
      AGENTS.slice(0, -1).map((agent, idx) => ({
        id: `${agent.name}-${AGENTS[idx + 1].name}`,
        source: agent.name,
        target: AGENTS[idx + 1].name,
        animated: currentAgent === AGENTS[idx + 1].name,
        style: { stroke: '#1e293b' },
      })),
    [currentAgent]
  );

  return (
    <div className="bg-panelBg border-b border-borderSubtle p-4 shrink-0">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center space-x-2">
          <Activity className="w-4 h-4 text-neonCyan" />
          <h3 className="text-xs font-mono font-bold text-slate-200 uppercase tracking-wider">
            Autonomous Multi-Agent Flow Pipeline
          </h3>
        </div>

        <div className="flex items-center space-x-4 text-xs font-mono">
          <span className="text-slate-400">
            Fix Loop Attempts: <span className="text-neonAmber font-bold">{attempts}</span>
          </span>
          <span className="text-slate-400">
            Agent Trace Logs: <span className="text-neonCyan font-bold">{logs.length}</span>
          </span>
        </div>
      </div>

      <div style={{ height: 110 }} className="rounded-lg overflow-hidden bg-[#0a0f1d]">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.15 }}
          proOptions={{ hideAttribution: true }}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable={false}
          panOnDrag={false}
          zoomOnScroll={false}
          zoomOnPinch={false}
          zoomOnDoubleClick={false}
        >
          <Background color="#1e293b" gap={16} size={1} />
        </ReactFlow>
      </div>
    </div>
  );
};
