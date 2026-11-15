import { useState, useEffect } from 'react';
import { Play, Loader2, Sparkles } from 'lucide-react';
import { useConversationStore } from '../stores/conversationStore';
import { getModels, getTemplates, createConversation } from '../api/client';
import type { ModelInfo, TemplateInfo, ConversationState } from '../types';

export function ConversationForm() {
  const {
    models,
    templates,
    setModels,
    setTemplates,
    setIsLoadingModels,
    setIsLoadingTemplates,
    isLoadingModels,
    isLoadingTemplates,
    isCreating,
    setIsCreating,
    addConversation,
    setActiveConversation,
    setCurrentView,
  } = useConversationStore();

  const [model1, setModel1] = useState('');
  const [model2, setModel2] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState('');
  const [language, setLanguage] = useState('en');
  const [maxTurns, setMaxTurns] = useState(50);
  const [mode, setMode] = useState('standard');
  const [error, setError] = useState('');

  // Load models and templates on mount
  useEffect(() => {
    const loadData = async () => {
      setIsLoadingModels(true);
      setIsLoadingTemplates(true);
      
      try {
        const [modelsResponse, templatesResponse] = await Promise.all([
          getModels(),
          getTemplates(),
        ]);
        
        const modelsData = modelsResponse as ModelInfo[];
        const templatesData = templatesResponse as Record<string, TemplateInfo[]>;
        
        setModels(modelsData);
        setTemplates(templatesData);
        
        // Set defaults
        if (modelsData.length > 0) {
          const defaultModel = modelsData.find(m => m.key === 'opus45') || modelsData[0];
          setModel1(defaultModel.key);
          setModel2(defaultModel.key);
        }
        
        const categories = Object.keys(templatesData);
        if (categories.length > 0) {
          setSelectedCategory(categories[0]);
          const categoryTemplates = templatesData[categories[0]];
          if (categoryTemplates && categoryTemplates.length > 0) {
            setSelectedTemplate(categoryTemplates[0].path);
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load data');
      } finally {
        setIsLoadingModels(false);
        setIsLoadingTemplates(false);
      }
    };
    
    loadData();
  }, [setModels, setTemplates, setIsLoadingModels, setIsLoadingTemplates]);

  // Update template when category changes
  useEffect(() => {
    if (selectedCategory && templates[selectedCategory]?.length > 0) {
      setSelectedTemplate(templates[selectedCategory][0].path);
    }
  }, [selectedCategory, templates]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsCreating(true);
    
    try {
      const result = await createConversation({
        model1,
        model2,
        template: selectedTemplate,
        language,
        max_turns: maxTurns,
        mode,
      }) as { id: string; status: string; models: string[]; template: string; max_turns: number };
      
      // Add conversation to store
      const newConversation: ConversationState = {
        id: result.id,
        status: 'running',
        models: result.models,
        template: result.template,
        current_turn: 0,
        max_turns: result.max_turns,
        total_tokens: 0,
        total_cost: 0,
        messages_count: 0,
        messages: [],
      };
      
      addConversation(newConversation);
      setActiveConversation(result.id);
      setCurrentView('conversation');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create conversation');
    } finally {
      setIsCreating(false);
    }
  };

  const currentTemplate = templates[selectedCategory]?.find(t => t.path === selectedTemplate);
  const availableLanguages = currentTemplate?.languages || ['en'];

  return (
    <div className="max-w-2xl mx-auto">
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-accent-primary to-purple-600 mb-4">
          <Sparkles className="w-8 h-8 text-white" />
        </div>
        <h1 className="text-3xl font-bold text-text-primary mb-2">
          New Conversation
        </h1>
        <p className="text-text-secondary">
          Configure and launch an AI-to-AI conversation
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Models Selection */}
        <div className="bg-bg-secondary rounded-xl p-6 border border-border-primary">
          <h2 className="text-lg font-semibold text-text-primary mb-4 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-accent-primary/20 text-accent-primary flex items-center justify-center text-sm">1</span>
            Select Models
          </h2>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Model 1 (LM1)
              </label>
              <select
                value={model1}
                onChange={(e) => setModel1(e.target.value)}
                disabled={isLoadingModels}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-primary/50 focus:border-accent-primary transition-colors"
              >
                {models.map((model) => (
                  <option key={model.key} value={model.key}>
                    {model.display_name} ({model.key}) - {model.company}
                  </option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Model 2 (LM2)
              </label>
              <select
                value={model2}
                onChange={(e) => setModel2(e.target.value)}
                disabled={isLoadingModels}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-primary/50 focus:border-accent-primary transition-colors"
              >
                {models.map((model) => (
                  <option key={model.key} value={model.key}>
                    {model.display_name} ({model.key}) - {model.company}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Template Selection */}
        <div className="bg-bg-secondary rounded-xl p-6 border border-border-primary">
          <h2 className="text-lg font-semibold text-text-primary mb-4 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-accent-secondary/20 text-accent-secondary flex items-center justify-center text-sm">2</span>
            Choose Template
          </h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Category
              </label>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                disabled={isLoadingTemplates}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-secondary/50 focus:border-accent-secondary transition-colors"
              >
                {Object.keys(templates).map((category) => (
                  <option key={category} value={category}>
                    {category.charAt(0).toUpperCase() + category.slice(1)}
                  </option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Template
              </label>
              <select
                value={selectedTemplate}
                onChange={(e) => setSelectedTemplate(e.target.value)}
                disabled={isLoadingTemplates}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-secondary/50 focus:border-accent-secondary transition-colors"
              >
                {templates[selectedCategory]?.map((template) => (
                  <option key={template.path} value={template.path}>
                    {template.name}
                  </option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Language
              </label>
              <div className="flex gap-4">
                {['en', 'es'].map((lang) => (
                  <label
                    key={lang}
                    className={`flex items-center gap-2 px-4 py-2 rounded-lg border cursor-pointer transition-colors ${
                      language === lang
                        ? 'bg-accent-secondary/20 border-accent-secondary text-accent-secondary'
                        : 'border-border-primary text-text-secondary hover:border-border-secondary'
                    } ${!availableLanguages.includes(lang) ? 'opacity-50 cursor-not-allowed' : ''}`}
                  >
                    <input
                      type="radio"
                      name="language"
                      value={lang}
                      checked={language === lang}
                      onChange={(e) => setLanguage(e.target.value)}
                      disabled={!availableLanguages.includes(lang)}
                      className="sr-only"
                    />
                    <span className="text-lg">{lang === 'en' ? '🇺🇸' : '🇪🇸'}</span>
                    <span>{lang === 'en' ? 'English' : 'Español'}</span>
                  </label>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Settings */}
        <div className="bg-bg-secondary rounded-xl p-6 border border-border-primary">
          <h2 className="text-lg font-semibold text-text-primary mb-4 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-accent-success/20 text-accent-success flex items-center justify-center text-sm">3</span>
            Settings
          </h2>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Max Turns
              </label>
              <input
                type="number"
                value={maxTurns}
                onChange={(e) => setMaxTurns(parseInt(e.target.value) || 50)}
                min={1}
                max={500}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-success/50 focus:border-accent-success transition-colors"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-2">
                Mode
              </label>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                className="w-full bg-bg-tertiary border border-border-primary rounded-lg px-4 py-2.5 text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-success/50 focus:border-accent-success transition-colors"
              >
                <option value="standard">Standard</option>
                <option value="introspective">Introspective</option>
              </select>
            </div>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-accent-error/10 border border-accent-error/30 rounded-lg px-4 py-3 text-accent-error">
            {error}
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isCreating || isLoadingModels || isLoadingTemplates}
          className="w-full bg-gradient-to-r from-accent-primary to-purple-600 hover:from-accent-primary/90 hover:to-purple-600/90 text-white font-semibold py-3 px-6 rounded-xl transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-accent-primary/25"
        >
          {isCreating ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Starting Conversation...
            </>
          ) : (
            <>
              <Play className="w-5 h-5" />
              Start Conversation
            </>
          )}
        </button>
      </form>
    </div>
  );
}
