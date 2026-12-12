"use client";

import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import mermaid from 'mermaid';
import { HelpCircle, Layers, Activity, RefreshCw } from 'lucide-react';
import { api } from '@/lib/api';
import type { ExplainResult } from '@/lib/types';

interface ExplainerViewProps {
  projectId: string;
}

let mermaidInitialized = false;

export const ExplainerView: React.FC<ExplainerViewProps> = ({ projectId }) => {
  const [data, setData] = useState<ExplainResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const diagramRef = useRef<HTMLDivElement>(null);
  const [diagramSvg, setDiagramSvg] = useState<string>('');

  useEffect(() => {
    if (projectId) {
      fetchExplanation();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  useEffect(() => {
    if (!data?.diagram_mermaid) {
      setDiagramSvg('');
      return;
    }
    if (!mermaidInitialized) {
      mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'strict' });
      mermaidInitialized = true;
    }
    const id = `mermaid-${Date.now()}`;
    mermaid
      .render(id, data.diagram_mermaid)
      .then(({ svg }) => setDiagramSvg(svg))
      .catch((err) => {
        console.error('Mermaid render error:', err);
        setDiagramSvg('');
      });
  }, [data?.diagram_mermaid]);

  const fetchExplanation = async () => {
    setLoading(true);
    try {
      const result = await api.explainProject(projectId);
      setData(result);
    } catch (e) {
      console.error('Fetch explanation error:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-[#070b16] overflow-y-auto p-6 space-y-6">
      <div className="flex items-center justify-between bg-panelBg border border-borderSubtle p-4 rounded-xl shadow-lg">
        <div className="flex items-center space-x-3">
          <HelpCircle className="w-6 h-6 text-neonCyan" />
          <div>
            <h3 className="font-bold text-sm font-mono text-slate-100">Code Architecture & Authentication Visualizer</h3>
            <p className="text-xs text-slate-400">LLM-grounded architecture diagram and route breakdown</p>
          </div>
        </div>

        <button
          onClick={fetchExplanation}
          className="p-2 bg-darkBg hover:bg-slate-800 border border-borderSubtle rounded-lg text-slate-300 transition"
          title="Re-analyze Repository"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-neonCyan' : ''}`} />
        </button>
      </div>

      {data && data.diagram_mermaid && (
        <div className="bg-panelBg border border-borderSubtle rounded-xl p-5 space-y-3 shadow-lg">
          <h4 className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-1.5">
            <Activity className="w-4 h-4 text-neonEmerald" />
            <span>Visual Architecture Sequence Flow Diagram</span>
          </h4>

          {diagramSvg ? (
            <div
              ref={diagramRef}
              className="bg-[#040711] border border-cyan-500/30 rounded-lg p-4 overflow-x-auto glow-cyan [&_svg]:mx-auto"
              dangerouslySetInnerHTML={{ __html: diagramSvg }}
            />
          ) : (
            <pre className="bg-[#040711] border border-cyan-500/30 text-neonCyan font-mono text-xs p-4 rounded-lg whitespace-pre-wrap leading-relaxed">
              {data.diagram_mermaid}
            </pre>
          )}
        </div>
      )}

      {data && data.explanation_markdown && (
        <div className="bg-panelBg border border-borderSubtle rounded-xl p-6 space-y-4 shadow-lg">
          <h4 className="font-mono text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-1.5">
            <Layers className="w-4 h-4 text-neonPurple" />
            <span>Detailed Codebase Breakdown</span>
          </h4>

          <div className="prose prose-invert prose-sm max-w-none font-sans bg-darkBg p-4 rounded-lg border border-borderSubtle prose-headings:font-mono prose-code:text-neonCyan prose-a:text-neonCyan">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{data.explanation_markdown}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
};
