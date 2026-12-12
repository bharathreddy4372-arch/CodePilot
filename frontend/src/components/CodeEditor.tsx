"use client";

import React, { useState, useEffect, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import { Save, CheckCircle, FileCode } from 'lucide-react';

interface CodeEditorProps {
  filePath: string;
  content: string;
  onSaveContent: (path: string, newContent: string) => void;
  readOnly?: boolean;
}

const EXT_TO_MONACO_LANG: Record<string, string> = {
  py: 'python', js: 'javascript', jsx: 'javascript', ts: 'typescript', tsx: 'typescript',
  json: 'json', html: 'html', css: 'css', md: 'markdown', sql: 'sql', yml: 'yaml', yaml: 'yaml',
  sh: 'shell', go: 'go', rs: 'rust', java: 'java', kt: 'kotlin', swift: 'swift', rb: 'ruby',
  php: 'php', cs: 'csharp', cpp: 'cpp', cc: 'cpp', c: 'c', h: 'c',
};

function inferMonacoLanguage(filePath: string): string {
  if (!filePath) return 'plaintext';
  if (filePath.toLowerCase().includes('dockerfile')) return 'dockerfile';
  const ext = filePath.split('.').pop()?.toLowerCase() || '';
  return EXT_TO_MONACO_LANG[ext] || 'plaintext';
}

export const CodeEditor: React.FC<CodeEditorProps> = ({
  filePath,
  content,
  onSaveContent,
  readOnly = false
}) => {
  const [editorContent, setEditorContent] = useState(content);
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    setEditorContent(content);
  }, [content, filePath]);

  const handleSave = useCallback(() => {
    onSaveContent(filePath, editorContent);
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2000);
  }, [filePath, editorContent, onSaveContent]);

  return (
    <div className="flex-1 flex flex-col bg-panelBg border-r border-borderSubtle h-full">
      <div className="h-10 bg-panelHeader border-b border-borderSubtle px-4 flex items-center justify-between shrink-0">
        <div className="flex items-center space-x-2">
          <FileCode className="w-4 h-4 text-neonCyan" />
          <span className="font-mono text-xs font-semibold text-slate-200">{filePath || 'No File Selected'}</span>
        </div>

        <div className="flex items-center space-x-2">
          {savedSuccess && (
            <span className="flex items-center space-x-1 text-neonEmerald text-xs font-mono">
              <CheckCircle className="w-3.5 h-3.5" />
              <span>Saved</span>
            </span>
          )}

          {!readOnly && (
            <button
              onClick={handleSave}
              className="flex items-center space-x-1 bg-cyan-950/70 hover:bg-cyan-900/90 text-neonCyan text-xs px-2.5 py-1 rounded border border-cyan-500/30 transition"
            >
              <Save className="w-3.5 h-3.5" />
              <span>Save File</span>
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        <Editor
          key={filePath}
          language={inferMonacoLanguage(filePath)}
          value={editorContent}
          theme="vs-dark"
          onChange={(value) => setEditorContent(value ?? '')}
          onMount={(editor, monaco) => {
            editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, handleSave);
          }}
          options={{
            readOnly,
            fontSize: 13,
            fontFamily: "'Fira Code', 'JetBrains Mono', Consolas, monospace",
            minimap: { enabled: true },
            scrollBeyondLastLine: false,
            automaticLayout: true,
            padding: { top: 12 },
          }}
        />
      </div>
    </div>
  );
};
