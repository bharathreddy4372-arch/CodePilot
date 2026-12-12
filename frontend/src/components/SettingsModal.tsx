"use client";

import React, { useState, useEffect } from 'react';
import { Settings as SettingsIcon, Key, Save, Check, Server, Eye, EyeOff } from 'lucide-react';
import { api } from '@/lib/api';
import type { SandboxStatus } from '@/lib/types';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const MODELS_BY_PROVIDER: Record<string, string[]> = {
  anthropic: ['claude-sonnet-5', 'claude-opus-5', 'claude-haiku-4-5-20251001'],
  openai: ['gpt-4o', 'gpt-4o-mini'],
  ollama: ['deepseek-coder', 'qwen2.5-coder', 'llama3', 'codellama', 'mistral'],
  local: [],
};

export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  const [provider, setProvider] = useState<string>('openai');
  const [apiKey, setApiKey] = useState<string>('');
  const [model, setModel] = useState<string>('gpt-4o');
  const [showKey, setShowKey] = useState<boolean>(false);
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);
  const [sandboxStatus, setSandboxStatus] = useState<SandboxStatus | null>(null);

  useEffect(() => {
    if (isOpen) {
      fetchSettings();
      fetchSandboxStatus();
    }
  }, [isOpen]);

  const fetchSettings = async () => {
    try {
      const data = await api.getSettings();
      if (data.provider) setProvider(data.provider);
      if (data.model) setModel(data.model);
    } catch (e) {
      console.error('Fetch settings error:', e);
    }
  };

  const fetchSandboxStatus = async () => {
    try {
      setSandboxStatus(await api.getSandboxStatus());
    } catch (e) {
      console.error('Fetch sandbox status error:', e);
    }
  };

  const handleSave = async () => {
    try {
      await api.updateSettings(provider, apiKey, model);
      setSavedSuccess(true);
      setTimeout(() => {
        setSavedSuccess(false);
        onClose();
      }, 1500);
    } catch (e) {
      console.error('Save settings error:', e);
    }
  };

  if (!isOpen) return null;

  const modelOptions = MODELS_BY_PROVIDER[provider] || [];

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-md flex items-center justify-center p-4">
      <div className="bg-panelBg border border-borderSubtle rounded-xl w-full max-w-xl p-6 space-y-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div className="flex items-center space-x-2 text-neonCyan font-mono">
            <SettingsIcon className="w-5 h-5" />
            <h3 className="font-bold text-base text-slate-100">LLM Provider & Sandbox Configuration</h3>
          </div>

          <button onClick={onClose} className="text-slate-400 hover:text-slate-200 text-xs font-mono">
            Close
          </button>
        </div>

        <div className="space-y-3 bg-darkBg p-4 rounded-lg border border-borderSubtle">
          <h4 className="text-xs font-mono font-bold text-slate-200 flex items-center space-x-1.5">
            <Key className="w-4 h-4 text-neonPurple" />
            <span>AI Model & API Key Settings</span>
          </h4>
          <p className="text-[11px] text-slate-500">
            Auto-selects Anthropic if both keys are set. Without any key, agents fall back to deterministic heuristics.
          </p>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-mono text-slate-400 mb-1">Provider</label>
              <select
                value={provider}
                onChange={(e) => {
                  const next = e.target.value;
                  setProvider(next);
                  const defaults = MODELS_BY_PROVIDER[next] || [];
                  if (defaults.length > 0) setModel(defaults[0]);
                }}
                className="w-full bg-panelBg border border-borderSubtle text-xs text-slate-200 px-3 py-2 rounded focus:outline-none focus:border-neonCyan font-mono"
              >
                <option value="anthropic">Anthropic (Claude)</option>
                <option value="openai">OpenAI (GPT-4o)</option>
                <option value="ollama">Ollama (Local LLM)</option>
                <option value="local">Built-in Offline Heuristics</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-mono text-slate-400 mb-1">Model Selection</label>
              <select
                value={model}
                onChange={(e) => setModel(e.target.value)}
                disabled={modelOptions.length === 0}
                className="w-full bg-panelBg border border-borderSubtle text-xs text-slate-200 px-3 py-2 rounded focus:outline-none focus:border-neonCyan font-mono disabled:opacity-40"
              >
                {modelOptions.length === 0 ? (
                  <option value="">N/A</option>
                ) : (
                  modelOptions.map((m) => <option key={m} value={m}>{m}</option>)
                )}
              </select>
            </div>
          </div>

          {provider !== 'local' && provider !== 'ollama' && (
            <div>
              <label className="block text-[11px] font-mono text-slate-400 mb-1">API Key</label>
              <div className="relative flex items-center">
                <input
                  type={showKey ? 'text' : 'password'}
                  placeholder={provider === 'anthropic' ? 'sk-ant-...' : 'sk-proj-...'}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="w-full bg-panelBg border border-borderSubtle text-xs text-slate-200 px-3 py-2 pr-10 rounded focus:outline-none focus:border-neonCyan font-mono"
                />
                <button
                  type="button"
                  onClick={() => setShowKey(!showKey)}
                  className="absolute right-2 text-slate-400 hover:text-slate-200"
                >
                  {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
          )}
        </div>

        {sandboxStatus && (
          <div className="space-y-2 bg-darkBg p-4 rounded-lg border border-borderSubtle">
            <h4 className="text-xs font-mono font-bold text-slate-200 flex items-center space-x-1.5">
              <Server className="w-4 h-4 text-neonEmerald" />
              <span>Sandbox Isolation Telemetry</span>
            </h4>

            <div className="grid grid-cols-2 gap-2 text-xs font-mono">
              <div className="bg-panelBg p-2 rounded border border-borderSubtle">
                <span className="text-slate-400 block text-[10px]">Execution Mode</span>
                <span className="text-neonCyan font-bold">{sandboxStatus.mode}</span>
              </div>

              <div className="bg-panelBg p-2 rounded border border-borderSubtle">
                <span className="text-slate-400 block text-[10px]">Docker Daemon</span>
                <span className={sandboxStatus.docker_available ? 'text-neonEmerald font-bold' : 'text-neonAmber font-bold'}>
                  {sandboxStatus.docker_available ? `Connected (${sandboxStatus.docker_version})` : 'Unavailable'}
                </span>
              </div>

              <div className="bg-panelBg p-2 rounded border border-borderSubtle">
                <span className="text-slate-400 block text-[10px]">CPU Quota</span>
                <span className="text-slate-200 font-bold">{sandboxStatus.cpu_limit} Core</span>
              </div>

              <div className="bg-panelBg p-2 rounded border border-borderSubtle">
                <span className="text-slate-400 block text-[10px]">Memory Limit</span>
                <span className="text-slate-200 font-bold">{sandboxStatus.memory_limit}</span>
              </div>

              <div className="col-span-2 bg-panelBg p-2 rounded border border-borderSubtle">
                <span className="text-slate-400 block text-[10px]">Supported Languages</span>
                <span className="text-slate-200">{sandboxStatus.supported_languages?.join(', ')}</span>
              </div>
            </div>
          </div>
        )}

        <div className="flex items-center justify-between pt-2">
          {savedSuccess ? (
            <span className="text-xs font-mono text-neonEmerald flex items-center space-x-1">
              <Check className="w-4 h-4" />
              <span>Settings saved successfully!</span>
            </span>
          ) : (
            <span />
          )}

          <div className="flex items-center space-x-2">
            <button
              onClick={onClose}
              className="px-4 py-2 text-xs text-slate-400 hover:text-slate-200"
            >
              Cancel
            </button>
            <button
              onClick={handleSave}
              className="flex items-center space-x-1.5 px-4 py-2 text-xs font-bold bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 text-slate-950 rounded-lg shadow glow-cyan"
            >
              <Save className="w-3.5 h-3.5" />
              <span>Save Config</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
