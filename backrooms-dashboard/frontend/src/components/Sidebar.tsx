import { Plus, MessageSquare, CheckCircle, XCircle, PauseCircle, PlayCircle, AlertCircle } from 'lucide-react';
import { useConversationStore } from '../stores/conversationStore';
import type { ConversationState } from '../types';

export function Sidebar() {
  const {
    conversations,
    activeConversationId,
    currentView,
    setActiveConversation,
    setCurrentView,
  } = useConversationStore();

  const activeConversations = conversations.filter(
    c => c.status === 'running' || c.status === 'paused'
  );
  const historyConversations = conversations.filter(
    c => c.status !== 'running' && c.status !== 'paused'
  );

  const handleNewConversation = () => {
    setActiveConversation(null);
    setCurrentView('form');
  };

  const handleSelectConversation = (id: string) => {
    setActiveConversation(id);
    setCurrentView('conversation');
  };

  const totalCost = conversations.reduce((sum, c) => sum + c.total_cost, 0);

  return (
    <div className="h-full flex flex-col bg-bg-secondary border-r border-border-primary">
      {/* Header */}
      <div className="p-4 border-b border-border-primary">
        <button
          onClick={handleNewConversation}
          className={`w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg font-medium transition-all ${
            currentView === 'form'
              ? 'bg-accent-primary text-white'
              : 'bg-bg-tertiary text-text-secondary hover:text-text-primary hover:bg-border-primary'
          }`}
        >
          <Plus size={18} />
          New Conversation
        </button>
      </div>

      {/* Active Conversations */}
      {activeConversations.length > 0 && (
        <div className="px-4 py-3">
          <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">
            Active ({activeConversations.length})
          </h3>
          <div className="space-y-1">
            {activeConversations.map((conv) => (
              <ConversationItem
                key={conv.id}
                conversation={conv}
                isActive={conv.id === activeConversationId}
                onClick={() => handleSelectConversation(conv.id)}
              />
            ))}
          </div>
        </div>
      )}

      {/* History */}
      {historyConversations.length > 0 && (
        <div className="flex-1 overflow-y-auto px-4 py-3">
          <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">
            History ({historyConversations.length})
          </h3>
          <div className="space-y-1">
            {historyConversations.map((conv) => (
              <ConversationItem
                key={conv.id}
                conversation={conv}
                isActive={conv.id === activeConversationId}
                onClick={() => handleSelectConversation(conv.id)}
              />
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {conversations.length === 0 && (
        <div className="flex-1 flex items-center justify-center p-4">
          <div className="text-center text-text-muted">
            <MessageSquare className="w-10 h-10 mx-auto mb-2 opacity-50" />
            <p className="text-sm">No conversations yet</p>
          </div>
        </div>
      )}

      {/* Stats Footer */}
      <div className="p-4 border-t border-border-primary">
        <div className="text-xs text-text-muted space-y-1">
          <div className="flex justify-between">
            <span>Total conversations</span>
            <span className="text-text-secondary">{conversations.length}</span>
          </div>
          <div className="flex justify-between">
            <span>Total cost</span>
            <span className="text-text-secondary">${totalCost.toFixed(4)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

interface ConversationItemProps {
  conversation: ConversationState;
  isActive: boolean;
  onClick: () => void;
}

function ConversationItem({ conversation, isActive, onClick }: ConversationItemProps) {
  const StatusIcon = getStatusIcon(conversation.status);
  const statusColor = getStatusColor(conversation.status);

  const templateName = conversation.template.split('/').pop()?.replace(/_/g, ' ') || conversation.template;

  return (
    <button
      onClick={onClick}
      className={`w-full text-left p-3 rounded-lg transition-colors ${
        isActive
          ? 'bg-accent-primary/20 border border-accent-primary/30'
          : 'hover:bg-bg-tertiary border border-transparent'
      }`}
    >
      <div className="flex items-start gap-3">
        <div className={`mt-0.5 ${statusColor}`}>
          <StatusIcon size={16} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-text-primary truncate">
            {templateName}
          </p>
          <p className="text-xs text-text-muted mt-0.5">
            {conversation.models.join(' ↔ ')}
          </p>
          <p className="text-xs text-text-muted mt-0.5">
            Turn {conversation.current_turn}/{conversation.max_turns}
          </p>
        </div>
      </div>
    </button>
  );
}

function getStatusIcon(status: string) {
  switch (status) {
    case 'running':
      return PlayCircle;
    case 'paused':
      return PauseCircle;
    case 'completed':
      return CheckCircle;
    case 'stopped':
    case 'error':
      return XCircle;
    default:
      return AlertCircle;
  }
}

function getStatusColor(status: string) {
  switch (status) {
    case 'running':
      return 'text-accent-success';
    case 'paused':
      return 'text-accent-warning';
    case 'completed':
      return 'text-accent-secondary';
    case 'stopped':
    case 'error':
      return 'text-accent-error';
    default:
      return 'text-text-muted';
  }
}
