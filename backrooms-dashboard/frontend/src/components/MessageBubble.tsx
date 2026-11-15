import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ChevronDown, ChevronUp, Clock, Coins, Hash } from 'lucide-react';
import type { Message } from '../types';

interface MessageBubbleProps {
  message: Message;
  isLM1: boolean;
}

export function MessageBubble({ message, isLM1 }: MessageBubbleProps) {
  const [showMeta, setShowMeta] = useState(false);

  const borderColor = isLM1 ? 'border-l-accent-primary' : 'border-l-accent-secondary';
  const actorColor = isLM1 ? 'text-accent-primary' : 'text-accent-secondary';
  const bgGradient = isLM1 
    ? 'bg-gradient-to-r from-accent-primary/5 to-transparent' 
    : 'bg-gradient-to-r from-accent-secondary/5 to-transparent';

  const formatCost = (cost: number | undefined) => {
    if (cost === undefined || cost === null) return '-';
    return `$${cost.toFixed(6)}`;
  };

  const formatTokens = (tokens: number | undefined) => {
    if (tokens === undefined || tokens === null) return '-';
    if (tokens >= 1000) return `${(tokens / 1000).toFixed(1)}K`;
    return tokens.toString();
  };

  const formatLatency = (ms: number | undefined) => {
    if (ms === undefined || ms === null) return '-';
    if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`;
    return `${Math.round(ms)}ms`;
  };

  return (
    <div className={`${bgGradient} rounded-lg border-l-4 ${borderColor} mb-4`}>
      <div className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className={`font-semibold ${actorColor}`}>
              {message.actor.toUpperCase()}
            </span>
            {message.model && (
              <span className="text-xs text-text-muted bg-bg-tertiary px-2 py-0.5 rounded">
                {message.model}
              </span>
            )}
            <span className="text-xs text-text-muted">
              Turn {message.turn}
            </span>
          </div>
          
          <button
            onClick={() => setShowMeta(!showMeta)}
            className="text-text-muted hover:text-text-secondary transition-colors p-1 rounded"
          >
            {showMeta ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>

        {/* Metadata (collapsible) */}
        {showMeta && (
          <div className="flex items-center gap-4 mb-3 text-xs text-text-muted bg-bg-tertiary/50 rounded-lg px-3 py-2">
            <div className="flex items-center gap-1">
              <Hash size={12} />
              <span>{formatTokens(message.tokens)} tokens</span>
            </div>
            <div className="flex items-center gap-1">
              <Clock size={12} />
              <span>{formatLatency(message.latency_ms)}</span>
            </div>
            <div className="flex items-center gap-1">
              <Coins size={12} />
              <span>{formatCost(message.cost)}</span>
            </div>
          </div>
        )}

        {/* Content */}
        <div className="message-content text-text-primary prose prose-invert prose-sm max-w-none">
          <ReactMarkdown 
            remarkPlugins={[remarkGfm]}
            components={{
              pre: ({ children }) => (
                <pre className="bg-bg-primary border border-border-primary rounded-lg p-4 overflow-x-auto">
                  {children}
                </pre>
              ),
              code: ({ className, children, ...props }) => {
                const match = /language-(\w+)/.exec(className || '');
                const isInline = !match;
                return isInline ? (
                  <code className="bg-bg-tertiary px-1.5 py-0.5 rounded text-accent-secondary" {...props}>
                    {children}
                  </code>
                ) : (
                  <code className={className} {...props}>
                    {children}
                  </code>
                );
              },
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  );
}

export function TypingIndicator({ actor, model, isLM1 }: { actor: string; model: string; isLM1: boolean }) {
  const borderColor = isLM1 ? 'border-l-accent-primary' : 'border-l-accent-secondary';
  const actorColor = isLM1 ? 'text-accent-primary' : 'text-accent-secondary';
  const bgGradient = isLM1 
    ? 'bg-gradient-to-r from-accent-primary/5 to-transparent' 
    : 'bg-gradient-to-r from-accent-secondary/5 to-transparent';

  return (
    <div className={`${bgGradient} rounded-lg border-l-4 ${borderColor} mb-4`}>
      <div className="p-4">
        <div className="flex items-center gap-2 mb-3">
          <span className={`font-semibold ${actorColor}`}>
            {actor.toUpperCase()}
          </span>
          <span className="text-xs text-text-muted bg-bg-tertiary px-2 py-0.5 rounded">
            {model}
          </span>
        </div>
        
        <div className="typing-indicator">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>
    </div>
  );
}
