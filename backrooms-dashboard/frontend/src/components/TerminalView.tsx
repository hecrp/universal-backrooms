import { useEffect, useRef } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import type { Message } from '../types';

// Ghostty-inspired terminal theme
const terminalTheme = {
  background: '#0c0c0c',
  foreground: '#cccccc',
  cursor: '#ffffff',
  cursorAccent: '#0c0c0c',
  selectionBackground: '#44475a',
  black: '#0c0c0c',
  red: '#c50f1f',
  green: '#13a10e',
  yellow: '#c19c00',
  blue: '#0037da',
  magenta: '#881798',
  cyan: '#3a96dd',
  white: '#cccccc',
  brightBlack: '#767676',
  brightRed: '#e74856',
  brightGreen: '#16c60c',
  brightYellow: '#f9f1a5',
  brightBlue: '#3b78ff',
  brightMagenta: '#b4009e',
  brightCyan: '#61d6d6',
  brightWhite: '#f2f2f2'
};

interface TerminalViewProps {
  messages: Message[];
  models: string[];
  template: string;
  sessionId: string;
  isTyping?: boolean;
  typingActor?: string;
  status?: string;
  error?: string;
  isRetrying?: boolean;
  retryInfo?: {
    actor: string;
    model: string;
    attempt: number;
    wait_seconds: number;
    error: string;
  };
}

export function TerminalView({ 
  messages, 
  models, 
  template, 
  sessionId,
  isTyping,
  typingActor,
  status,
  error,
  isRetrying,
  retryInfo
}: TerminalViewProps) {
  const terminalRef = useRef<HTMLDivElement>(null);
  const terminalInstance = useRef<Terminal | null>(null);
  const fitAddon = useRef<FitAddon | null>(null);
  const lastMessageCount = useRef(0);
  const isInitialized = useRef(false);

  // Initialize terminal
  useEffect(() => {
    if (!terminalRef.current || isInitialized.current) return;

    const terminal = new Terminal({
      theme: terminalTheme,
      fontSize: 14,
      fontFamily: 'JetBrains Mono, Menlo, Monaco, "Courier New", monospace',
      cursorBlink: false,
      scrollback: 10000,
      convertEol: true,
      allowProposedApi: true,
      disableStdin: true,
    });

    const fit = new FitAddon();
    terminal.loadAddon(fit);
    terminal.open(terminalRef.current);

    // Initial fit
    setTimeout(() => fit.fit(), 100);

    terminalInstance.current = terminal;
    fitAddon.current = fit;
    isInitialized.current = true;

    // Write session header
    writeSessionHeader(terminal, models, template, sessionId);

    return () => {
      terminal.dispose();
      isInitialized.current = false;
    };
  }, [models, template, sessionId]);

  // Handle status changes (especially errors)
  useEffect(() => {
    const terminal = terminalInstance.current;
    if (!terminal || !isInitialized.current) return;

    if (status === 'error' && error) {
      terminal.writeln('');
      terminal.writeln('\x1b[1;31m╔════════════════════════════════════════════════════════════════════╗\x1b[0m');
      terminal.writeln('\x1b[1;31m║  ERROR                                                             ║\x1b[0m');
      terminal.writeln('\x1b[1;31m╠════════════════════════════════════════════════════════════════════╣\x1b[0m');
      const errorLines = error.match(/.{1,66}/g) || [error];
      for (const line of errorLines) {
        terminal.writeln(`\x1b[1;31m║\x1b[0m  ${line.padEnd(66)}  \x1b[1;31m║\x1b[0m`);
      }
      terminal.writeln('\x1b[1;31m╚════════════════════════════════════════════════════════════════════╝\x1b[0m');
      terminal.writeln('');
    } else if (status === 'running' && messages.length === 0) {
      terminal.writeln('');
      terminal.writeln('\x1b[33m⏳ Waiting for first response...\x1b[0m');
    }
  }, [status, error, messages.length]);

  // Handle window resize
  useEffect(() => {
    const handleResize = () => {
      if (fitAddon.current) {
        setTimeout(() => fitAddon.current?.fit(), 100);
      }
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Write new messages to terminal
  useEffect(() => {
    const terminal = terminalInstance.current;
    if (!terminal || !isInitialized.current) return;

    // Only write new messages
    const newMessages = messages.slice(lastMessageCount.current);
    
    for (const message of newMessages) {
      writeMessage(terminal, message, models);
    }

    lastMessageCount.current = messages.length;

    // Auto scroll to bottom
    terminal.scrollToBottom();
  }, [messages, models]);

  // Handle typing indicator
  useEffect(() => {
    const terminal = terminalInstance.current;
    if (!terminal) return;

    // We don't need to write typing indicator to terminal
    // as the actual message will come through
  }, [isTyping, typingActor]);

  return (
    <div className="flex flex-col h-full bg-[#0c0c0c] rounded-lg overflow-hidden">
      {/* Terminal title bar */}
      <div className="flex items-center gap-2 px-4 py-3 bg-[#1a1a1a] border-b border-[#2a2a2a]">
        <div className="flex gap-2">
          <div className="w-3 h-3 rounded-full bg-[#ff5f56]" />
          <div className="w-3 h-3 rounded-full bg-[#ffbd2e]" />
          <div className="w-3 h-3 rounded-full bg-[#27ca40]" />
        </div>
        <span className="ml-3 text-sm text-[#888] font-mono">
          {sessionId || 'Backrooms Terminal'}
        </span>
        {isRetrying && retryInfo ? (
          <span className="ml-auto text-xs text-yellow-400 animate-pulse font-mono">
            ⚠️ {retryInfo.actor.toUpperCase()} retrying (attempt {retryInfo.attempt}, waiting {retryInfo.wait_seconds}s)
          </span>
        ) : isTyping ? (
          <span className="ml-auto text-xs text-cyan-400 animate-pulse">
            {typingActor?.toUpperCase()} generating...
          </span>
        ) : null}
      </div>

      {/* Terminal content */}
      <div 
        ref={terminalRef} 
        className="flex-1 p-2"
        style={{ minHeight: 0 }}
      />
    </div>
  );
}

function writeSessionHeader(terminal: Terminal, models: string[], template: string, sessionId: string) {
  const width = 70;
  const border = '═'.repeat(width - 2);
  
  terminal.writeln('');
  terminal.writeln(`\x1b[1;36m╔${border}╗\x1b[0m`);
  terminal.writeln(`\x1b[1;36m║\x1b[0m  \x1b[1;37mBACKROOMS SESSION\x1b[0m${' '.repeat(width - 22)}\x1b[1;36m║\x1b[0m`);
  terminal.writeln(`\x1b[1;36m╠${border}╣\x1b[0m`);
  terminal.writeln(`\x1b[1;36m║\x1b[0m  \x1b[33mModels:\x1b[0m    ${models.join(' ↔ ').padEnd(width - 16)}\x1b[1;36m║\x1b[0m`);
  terminal.writeln(`\x1b[1;36m║\x1b[0m  \x1b[33mTemplate:\x1b[0m  ${template.padEnd(width - 16)}\x1b[1;36m║\x1b[0m`);
  terminal.writeln(`\x1b[1;36m║\x1b[0m  \x1b[33mSession:\x1b[0m   ${sessionId.substring(0, width - 18).padEnd(width - 16)}\x1b[1;36m║\x1b[0m`);
  terminal.writeln(`\x1b[1;36m╚${border}╝\x1b[0m`);
  terminal.writeln('');
}

function writeMessage(terminal: Terminal, message: Message, models: string[]) {
  const isLM1 = message.actor === 'lm1';
  const actorColor = isLM1 ? '\x1b[1;35m' : '\x1b[1;36m'; // Magenta for LM1, Cyan for LM2
  const model = message.model || models[isLM1 ? 0 : 1] || message.actor;
  
  // Turn separator
  terminal.writeln('');
  terminal.writeln(`\x1b[2m${'─'.repeat(70)}\x1b[0m`);
  
  // Turn header with actor info
  const turnInfo = `▶ Turn ${message.turn} │ ${message.actor.toUpperCase()} (${model})`;
  const tokenInfo = message.tokens ? ` │ ${message.tokens} tokens` : '';
  const latencyInfo = message.latency_ms ? ` │ ${Math.round(message.latency_ms)}ms` : '';
  const costInfo = message.cost ? ` │ $${message.cost.toFixed(6)}` : '';
  
  terminal.writeln(`${actorColor}${turnInfo}${tokenInfo}${latencyInfo}${costInfo}\x1b[0m`);
  terminal.writeln('');
  
  // Message content - preserve ANSI codes and formatting
  const lines = message.content.split('\n');
  for (const line of lines) {
    terminal.writeln(line);
  }
}

// Export a simpler version for welcome state
export function TerminalWelcome() {
  const terminalRef = useRef<HTMLDivElement>(null);
  const terminalInstance = useRef<Terminal | null>(null);
  const fitAddon = useRef<FitAddon | null>(null);

  useEffect(() => {
    if (!terminalRef.current) return;

    const terminal = new Terminal({
      theme: terminalTheme,
      fontSize: 14,
      fontFamily: 'JetBrains Mono, Menlo, Monaco, "Courier New", monospace',
      cursorBlink: false,
      scrollback: 100,
      convertEol: true,
      disableStdin: true,
    });

    const fit = new FitAddon();
    terminal.loadAddon(fit);
    terminal.open(terminalRef.current);
    setTimeout(() => fit.fit(), 100);

    terminalInstance.current = terminal;
    fitAddon.current = fit;

    // Welcome message
    terminal.writeln('');
    terminal.writeln('');
    terminal.writeln('  \x1b[2m╭──────────────────────────────────────────────────╮\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m                                                  \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m  \x1b[1;36mBackrooms Terminal\x1b[0m                             \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m                                                  \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m  \x1b[37mStart a new conversation to begin.\x1b[0m             \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m  \x1b[37mOr select one from the sidebar.\x1b[0m                \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m│\x1b[0m                                                  \x1b[2m│\x1b[0m');
    terminal.writeln('  \x1b[2m╰──────────────────────────────────────────────────╯\x1b[0m');
    terminal.writeln('');

    const handleResize = () => {
      setTimeout(() => fit.fit(), 100);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      terminal.dispose();
    };
  }, []);

  return (
    <div className="flex flex-col h-full bg-[#0c0c0c] rounded-lg overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 bg-[#1a1a1a] border-b border-[#2a2a2a]">
        <div className="flex gap-2">
          <div className="w-3 h-3 rounded-full bg-[#ff5f56]" />
          <div className="w-3 h-3 rounded-full bg-[#ffbd2e]" />
          <div className="w-3 h-3 rounded-full bg-[#27ca40]" />
        </div>
        <span className="ml-3 text-sm text-[#888] font-mono">
          Backrooms Terminal
        </span>
      </div>
      <div ref={terminalRef} className="flex-1 p-2" style={{ minHeight: 0 }} />
    </div>
  );
}
