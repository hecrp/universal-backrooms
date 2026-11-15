import { useConversationStore } from '../stores/conversationStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { TerminalView, TerminalWelcome } from './TerminalView';
import { StatusBar } from './StatusBar';
import { ArrowLeft } from 'lucide-react';

export function ConversationView() {
  const {
    activeConversationId,
    conversations,
    typingActors,
    setCurrentView,
    setActiveConversation,
  } = useConversationStore();

  const conversation = conversations.find(c => c.id === activeConversationId);
  const typingInfo = activeConversationId ? typingActors.get(activeConversationId) : null;

  // Connect to WebSocket for the active conversation
  const { pause, resume, stop } = useWebSocket(activeConversationId);

  const handleBack = () => {
    setActiveConversation(null);
    setCurrentView('form');
  };

  if (!conversation) {
    return (
      <div className="flex flex-col h-full">
        <div className="flex items-center gap-4 p-4 border-b border-border-primary bg-bg-secondary">
          <button
            onClick={handleBack}
            className="p-2 rounded-lg hover:bg-bg-tertiary transition-colors text-text-secondary hover:text-text-primary"
          >
            <ArrowLeft size={20} />
          </button>
          <div className="flex-1">
            <h2 className="font-semibold text-text-primary">No conversation selected</h2>
          </div>
        </div>
        <div className="flex-1 p-4">
          <TerminalWelcome />
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center gap-4 p-4 border-b border-border-primary bg-bg-secondary">
        <button
          onClick={handleBack}
          className="p-2 rounded-lg hover:bg-bg-tertiary transition-colors text-text-secondary hover:text-text-primary"
        >
          <ArrowLeft size={20} />
        </button>
        
        <div className="flex-1">
          <h2 className="font-semibold text-text-primary">
            {conversation.template.split('/').pop()?.replace(/_/g, ' ')}
          </h2>
          <p className="text-sm text-text-secondary">
            {conversation.models.join(' ↔ ')} • Turn {conversation.current_turn}/{conversation.max_turns}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusIndicator status={conversation.status} />
        </div>
      </div>

      {/* Terminal View */}
      <div className="flex-1 p-4 min-h-0">
        <TerminalView
          messages={conversation.messages}
          models={conversation.models}
          template={conversation.template}
          sessionId={conversation.id}
          isTyping={!!typingInfo}
          typingActor={typingInfo?.actor}
          status={conversation.status}
          error={conversation.error}
          isRetrying={conversation.is_retrying}
          retryInfo={conversation.retry_info}
        />
      </div>

      {/* Status Bar */}
      <StatusBar
        conversation={conversation}
        onPause={pause}
        onResume={resume}
        onStop={stop}
      />
    </div>
  );
}

function StatusIndicator({ status }: { status: string }) {
  const statusConfig: Record<string, { color: string; text: string }> = {
    created: { color: 'bg-text-muted', text: 'Created' },
    running: { color: 'bg-accent-success animate-pulse', text: 'Running' },
    paused: { color: 'bg-accent-warning', text: 'Paused' },
    completed: { color: 'bg-accent-secondary', text: 'Completed' },
    stopped: { color: 'bg-accent-error', text: 'Stopped' },
    error: { color: 'bg-accent-error', text: 'Error' },
  };

  const config = statusConfig[status] || statusConfig.created;

  return (
    <div className="flex items-center gap-2">
      <div className={`w-2 h-2 rounded-full ${config.color}`} />
      <span className="text-sm text-text-secondary">{config.text}</span>
    </div>
  );
}
