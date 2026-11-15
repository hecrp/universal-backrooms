import { Pause, Play, Square, Download, Hash, Coins, Clock } from 'lucide-react';
import type { ConversationState } from '../types';

interface StatusBarProps {
  conversation: ConversationState;
  onPause: () => void;
  onResume: () => void;
  onStop: () => void;
}

export function StatusBar({ conversation, onPause, onResume, onStop }: StatusBarProps) {
  const isRunning = conversation.status === 'running';
  const isPaused = conversation.status === 'paused';
  const isActive = isRunning || isPaused;

  const formatTokens = (tokens: number) => {
    if (tokens >= 1000000) return `${(tokens / 1000000).toFixed(2)}M`;
    if (tokens >= 1000) return `${(tokens / 1000).toFixed(1)}K`;
    return tokens.toString();
  };

  const formatCost = (cost: number) => {
    return `$${cost.toFixed(4)}`;
  };

  const handleExport = () => {
    const data = {
      id: conversation.id,
      models: conversation.models,
      template: conversation.template,
      messages: conversation.messages,
      stats: {
        total_turns: conversation.current_turn,
        total_tokens: conversation.total_tokens,
        total_cost: conversation.total_cost,
      },
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${conversation.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="border-t border-border-primary bg-bg-secondary px-4 py-3">
      <div className="flex items-center justify-between">
        {/* Stats */}
        <div className="flex items-center gap-6 text-sm">
          <div className="flex items-center gap-2 text-text-secondary">
            <Clock size={16} className="text-text-muted" />
            <span>
              Turn <span className="text-text-primary font-medium">{conversation.current_turn}</span>
              <span className="text-text-muted">/{conversation.max_turns}</span>
            </span>
          </div>
          
          <div className="flex items-center gap-2 text-text-secondary">
            <Hash size={16} className="text-text-muted" />
            <span>
              <span className="text-text-primary font-medium">{formatTokens(conversation.total_tokens)}</span>
              <span className="text-text-muted"> tokens</span>
            </span>
          </div>
          
          <div className="flex items-center gap-2 text-text-secondary">
            <Coins size={16} className="text-text-muted" />
            <span>
              <span className="text-text-primary font-medium">{formatCost(conversation.total_cost)}</span>
            </span>
          </div>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-2">
          {isActive && (
            <>
              {isRunning ? (
                <button
                  onClick={onPause}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-accent-warning/20 text-accent-warning hover:bg-accent-warning/30 transition-colors"
                >
                  <Pause size={16} />
                  <span className="text-sm font-medium">Pause</span>
                </button>
              ) : (
                <button
                  onClick={onResume}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-accent-success/20 text-accent-success hover:bg-accent-success/30 transition-colors"
                >
                  <Play size={16} />
                  <span className="text-sm font-medium">Resume</span>
                </button>
              )}
              
              <button
                onClick={onStop}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-accent-error/20 text-accent-error hover:bg-accent-error/30 transition-colors"
              >
                <Square size={16} />
                <span className="text-sm font-medium">Stop</span>
              </button>
            </>
          )}
          
          <button
            onClick={handleExport}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-bg-tertiary text-text-secondary hover:text-text-primary hover:bg-border-primary transition-colors"
          >
            <Download size={16} />
            <span className="text-sm font-medium">Export</span>
          </button>
        </div>
      </div>
    </div>
  );
}
