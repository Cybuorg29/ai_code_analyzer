"use client";

import React, { useState } from "react";
import { api, Citation, LLMConfig, ProviderType } from "@/lib/api";
import { Send, Sparkles, FileCode2, Loader2, Bot, User } from "lucide-react";

interface Props {
  repoId: string;
  repoName: string;
  onOpenModule: (filePath: string) => void;
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  providerUsed?: string;
}

const STARTER_QUESTIONS = [
  "How are the modules connected in this repository?",
  "Walk me through the main execution workflow end-to-end.",
  "What are the most important classes and functions?",
  "Where are entry points or API routes defined?",
];

export default function AskTab({ repoId, repoName, onOpenModule }: Props) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [provider, setProvider] = useState<ProviderType>("static");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");

  const handleAsk = async (qText?: string) => {
    const q = (qText ?? question).trim();
    if (!q || loading) return;

    setQuestion("");
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setLoading(true);

    const llm: LLMConfig = {
      provider,
      ...(model.trim() ? { model: model.trim() } : {}),
      ...(apiKey.trim() ? { api_key: apiKey.trim() } : {}),
    };

    try {
      const res = await api.askRepo(repoId, q, llm);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          citations: res.citations,
          providerUsed: res.provider_used,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${err instanceof Error ? err.message : "Failed to query knowledge base"}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Provider Settings Bar */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-3.5 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1.5 text-xs font-medium text-slate-300">
          <Sparkles className="w-4 h-4 text-indigo-400" />
          Q&A Provider:
        </div>
        <select
          value={provider}
          onChange={(e) => setProvider(e.target.value as ProviderType)}
          className="px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
        >
          <option value="static">Static Knowledge Base (No API Key)</option>
          <option value="gemini">Google Gemini</option>
          <option value="openai">OpenAI</option>
          <option value="ollama">Local Ollama</option>
        </select>

        {(provider === "gemini" || provider === "openai") && (
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={`${provider === "gemini" ? "Gemini" : "OpenAI"} API Key (or set in .env)`}
            className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 w-56 focus:outline-none focus:border-indigo-500"
          />
        )}

        {provider !== "static" && (
          <input
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder={
              provider === "gemini"
                ? "gemini-2.5-flash"
                : provider === "openai"
                ? "gpt-4o-mini"
                : "qwen2.5-coder:7b"
            }
            className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 w-44 focus:outline-none focus:border-indigo-500"
          />
        )}
      </div>

      {/* Chat Container */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/40 flex flex-col min-h-[460px] max-h-[640px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {messages.length === 0 ? (
            <div className="py-8 text-center space-y-5">
              <div className="space-y-1">
                <h3 className="text-base font-semibold text-slate-200">
                  Ask the {repoName} Knowledge Base
                </h3>
                <p className="text-xs text-slate-400">
                  Searches AST symbols, module dependencies, and traced workflows to answer with file citations.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {STARTER_QUESTIONS.map((sq) => (
                  <button
                    key={sq}
                    onClick={() => handleAsk(sq)}
                    className="text-xs px-3 py-2 rounded-lg border border-slate-800 bg-slate-900 hover:border-indigo-500/50 hover:text-indigo-200 text-slate-300 transition"
                  >
                    {sq}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, idx) => (
              <div key={idx} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}>
                {msg.role === "assistant" && (
                  <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center shrink-0 mt-0.5">
                    <Bot className="w-4 h-4 text-indigo-300" />
                  </div>
                )}

                <div
                  className={`max-w-3xl rounded-xl p-4 space-y-3 ${
                    msg.role === "user"
                      ? "bg-indigo-600 text-white text-sm"
                      : "bg-slate-950/70 border border-slate-800 text-slate-200 text-sm"
                  }`}
                >
                  <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>

                  {msg.citations && msg.citations.length > 0 && (
                    <div className="pt-2 border-t border-slate-800/80 space-y-1.5">
                      <div className="text-[11px] font-medium text-slate-400">Citations</div>
                      <div className="flex flex-wrap gap-1.5">
                        {msg.citations.map((c, cIdx) => (
                          <button
                            key={cIdx}
                            onClick={() => onOpenModule(c.file_path)}
                            className="inline-flex items-center gap-1 text-[11px] font-mono px-2 py-1 rounded bg-slate-900 hover:bg-indigo-600/30 border border-slate-700 text-cyan-300 transition"
                          >
                            <FileCode2 className="w-3 h-3" />
                            {c.file_path}
                            {c.symbol_name ? `:${c.symbol_name}` : ""} (L{c.start_line})
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {msg.providerUsed && (
                    <div className="text-[10px] text-slate-500">Answered via {msg.providerUsed}</div>
                  )}
                </div>

                {msg.role === "user" && (
                  <div className="w-7 h-7 rounded-lg bg-slate-800 flex items-center justify-center shrink-0 mt-0.5">
                    <User className="w-4 h-4 text-slate-300" />
                  </div>
                )}
              </div>
            ))
          )}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
              Retrieving context and synthesizing answer...
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAsk();
          }}
          className="p-3 border-t border-slate-800 flex gap-2"
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask how a module, function, or workflow works..."
            className="flex-1 px-3.5 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium inline-flex items-center gap-1.5 transition"
          >
            <Send className="w-4 h-4" />
            Ask
          </button>
        </form>
      </div>
    </div>
  );
}
