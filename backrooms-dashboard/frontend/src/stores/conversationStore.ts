import { create } from 'zustand';
import type { 
  ModelInfo, 
  TemplateInfo, 
  ConversationState, 
  Message,
  ConversationView 
} from '../types';

interface ConversationStore {
  // Available options
  models: ModelInfo[];
  templates: Record<string, TemplateInfo[]>;
  
  // Current state
  conversations: ConversationState[];
  activeConversationId: string | null;
  currentView: ConversationView;
  
  // Loading states
  isLoadingModels: boolean;
  isLoadingTemplates: boolean;
  isCreating: boolean;
  
  // Typing indicators
  typingActors: Map<string, { actor: string; model: string }>;
  
  // Actions
  setModels: (models: ModelInfo[]) => void;
  setTemplates: (templates: Record<string, TemplateInfo[]>) => void;
  setConversations: (conversations: ConversationState[]) => void;
  setActiveConversation: (id: string | null) => void;
  setCurrentView: (view: ConversationView) => void;
  setIsLoadingModels: (loading: boolean) => void;
  setIsLoadingTemplates: (loading: boolean) => void;
  setIsCreating: (creating: boolean) => void;
  
  // Conversation management
  addConversation: (conversation: ConversationState) => void;
  updateConversation: (id: string, updates: Partial<ConversationState>) => void;
  addMessage: (conversationId: string, message: Message) => void;
  setMessages: (conversationId: string, messages: Message[]) => void;
  
  // Typing indicators
  setTyping: (conversationId: string, actor: string, model: string) => void;
  clearTyping: (conversationId: string) => void;
  
  // Helpers
  getActiveConversation: () => ConversationState | null;
}

export const useConversationStore = create<ConversationStore>((set, get) => ({
  // Initial state
  models: [],
  templates: {},
  conversations: [],
  activeConversationId: null,
  currentView: 'form',
  isLoadingModels: false,
  isLoadingTemplates: false,
  isCreating: false,
  typingActors: new Map(),
  
  // Setters
  setModels: (models) => set({ models }),
  setTemplates: (templates) => set({ templates }),
  setConversations: (conversations) => set({ conversations }),
  setActiveConversation: (id) => set({ activeConversationId: id }),
  setCurrentView: (view) => set({ currentView: view }),
  setIsLoadingModels: (loading) => set({ isLoadingModels: loading }),
  setIsLoadingTemplates: (loading) => set({ isLoadingTemplates: loading }),
  setIsCreating: (creating) => set({ isCreating: creating }),
  
  // Conversation management
  addConversation: (conversation) => set((state) => ({
    conversations: [...state.conversations, conversation]
  })),
  
  updateConversation: (id, updates) => set((state) => ({
    conversations: state.conversations.map((conv) =>
      conv.id === id ? { ...conv, ...updates } : conv
    )
  })),
  
  addMessage: (conversationId, message) => set((state) => ({
    conversations: state.conversations.map((conv) =>
      conv.id === conversationId
        ? { ...conv, messages: [...conv.messages, message] }
        : conv
    )
  })),
  
  setMessages: (conversationId, messages) => set((state) => ({
    conversations: state.conversations.map((conv) =>
      conv.id === conversationId
        ? { ...conv, messages }
        : conv
    )
  })),
  
  // Typing indicators
  setTyping: (conversationId, actor, model) => set((state) => {
    const newMap = new Map(state.typingActors);
    newMap.set(conversationId, { actor, model });
    return { typingActors: newMap };
  }),
  
  clearTyping: (conversationId) => set((state) => {
    const newMap = new Map(state.typingActors);
    newMap.delete(conversationId);
    return { typingActors: newMap };
  }),
  
  // Helpers
  getActiveConversation: () => {
    const state = get();
    return state.conversations.find((c) => c.id === state.activeConversationId) || null;
  },
}));
