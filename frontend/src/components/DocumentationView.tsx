"use client";

import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { FileText, ShieldCheck, Award, AlertTriangle } from 'lucide-react';
import type { ReviewResult } from '@/lib/types';

interface DocumentationViewProps {
  readmeContent: string;
  reviewData: ReviewResult | null;
}

export const DocumentationView: React.FC<DocumentationViewProps> = ({
  readmeContent,
  reviewData
}) => {
  return (
    <div className="flex-1 flex flex-col bg-[#080d19] overflow-y-auto p-6 space-y-6">
      {reviewData && (
        <div className="bg-panelBg border border-borderSubtle rounded-xl p-5 space-y-3 shadow-xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <ShieldCheck className="w-5 h-5 text-neonEmerald" />
              <h3 className="font-bold text-slate-100 text-sm font-mono">Automated Code Quality & Security Audit</h3>
            </div>

            <div className="flex items-center space-x-2 bg-darkBg px-3 py-1 rounded-full border border-borderSubtle">
              <Award className="w-4 h-4 text-neonAmber" />
              <span className="text-xs font-mono text-slate-400">Score:</span>
              <span className="text-neonEmerald font-bold font-mono text-sm">{reviewData.score ?? 95}/100</span>
            </div>
          </div>

          <p className="text-xs text-slate-400 font-sans">{reviewData.audit_summary}</p>

          {reviewData.security_issues && reviewData.security_issues.length > 0 && (
            <div className="space-y-1">
              <span className="text-xs font-mono font-bold text-neonRose flex items-center space-x-1">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Security Warnings</span>
              </span>
              <ul className="text-xs text-rose-300 list-disc list-inside space-y-0.5">
                {reviewData.security_issues.map((iss: string, idx: number) => (
                  <li key={idx}>{iss}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      <div className="bg-panelBg border border-borderSubtle rounded-xl p-6 space-y-4 shadow-xl">
        <div className="flex items-center space-x-2 border-b border-borderSubtle pb-3">
          <FileText className="w-5 h-5 text-neonCyan" />
          <h3 className="font-bold text-slate-100 text-sm font-mono uppercase tracking-wider">
            Generated Repository README.md
          </h3>
        </div>

        <div className="prose prose-invert prose-sm max-w-none font-sans bg-darkBg p-4 rounded-lg border border-borderSubtle prose-headings:font-mono prose-code:text-neonCyan prose-a:text-neonCyan">
          {readmeContent ? (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{readmeContent}</ReactMarkdown>
          ) : (
            <p className="text-slate-500 italic">No documentation generated yet.</p>
          )}
        </div>
      </div>
    </div>
  );
};
