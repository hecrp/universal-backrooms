import { useConversationStore } from './stores/conversationStore';
import { Sidebar } from './components/Sidebar';
import { ConversationForm } from './components/ConversationForm';
import { ConversationView } from './components/ConversationView';
import { Sparkles, Github } from 'lucide-react';

function App() {
  const { currentView } = useConversationStore();

  return (
    <div className="h-screen flex flex-col bg-bg-primary">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-border-primary bg-bg-secondary">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-accent-primary to-purple-600 flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-text-primary">Backrooms Dashboard</h1>
            <p className="text-xs text-text-muted">AI Conversation Control Center</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="p-2 rounded-lg text-text-muted hover:text-text-secondary hover:bg-bg-tertiary transition-colors"
          >
            <Github size={20} />
          </a>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar */}
        <div className="w-72 flex-shrink-0">
          <Sidebar />
        </div>

        {/* Main Panel */}
        <main className="flex-1 overflow-hidden">
          {currentView === 'form' ? (
            <div className="h-full overflow-y-auto p-8">
              <ConversationForm />
            </div>
          ) : (
            <ConversationView />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
