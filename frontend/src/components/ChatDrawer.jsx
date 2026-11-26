import React, { useState, useRef, useEffect } from 'react';
import { X, Send, Sparkles, MessageSquare, Bot, User, Film, ArrowRight } from 'lucide-react';
import { movieService } from '../services/api';

export default function ChatDrawer({ isOpen, onClose, onSelectMovie }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: "Hello! I am your CineTail AI Scout. Ask me to discover underrated movies, find hidden gems similar to your favorites, or recommend by mood (e.g. *'Suggest mind-bending psychological thrillers from the 90s'* or *'Find hidden gems like The Matrix'*).",
      movies: []
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const SUGGESTED_PROMPTS = [
    "Find hidden gems similar to The Matrix",
    "Recommend underrated psychological thrillers",
    "Suggest lesser-known emotional movies",
    "Show me mind-bending sci-fi discoveries"
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  if (!isOpen) return null;

  const handleSend = async (textToSend) => {
    const query = textToSend || input;
    if (!query.trim() || loading) return;

    const userMsg = { role: 'user', text: query };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await movieService.sendChatMessage(query);
      const assistantMsg = {
        role: 'assistant',
        text: res.data.reply,
        movies: res.data.movies || []
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: "I encountered an error retrieving recommendations. Please try again.", movies: [] }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-black/60 backdrop-blur-xs flex justify-end animate-fade-in">
      <div 
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-lg h-full bg-[#0b0f19] border-l border-white/10 flex flex-col shadow-2xl animate-slide-left"
      >
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/60">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-purple-600 to-indigo-600 flex items-center justify-center text-white shadow-md shadow-indigo-600/30">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-1.5">
                AI Movie Scout
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-semibold">
                  Zero Hallucination
                </span>
              </h3>
              <p className="text-[11px] text-slate-400">Grounded strictly in the 27,000+ MovieLens catalog</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Message Log */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`max-w-[90%] rounded-2xl p-3.5 text-xs sm:text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-amber-500 text-black font-medium'
                    : 'bg-slate-900/90 text-slate-200 border border-slate-800'
                }`}
              >
                <p className="whitespace-pre-line">{msg.text}</p>
              </div>

              {/* Attached Grounded Movie Cards */}
              {msg.movies && msg.movies.length > 0 && (
                <div className="mt-3 w-full space-y-2">
                  <p className="text-[11px] font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1">
                    <Sparkles className="w-3 h-3" />
                    Verified Catalog Recommendations
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {msg.movies.map((m) => (
                      <div
                        key={m.movieId}
                        onClick={() => {
                          onSelectMovie(m);
                          onClose();
                        }}
                        className="p-2.5 rounded-xl bg-slate-950/80 border border-slate-800 hover:border-amber-500/40 cursor-pointer transition-all flex items-center gap-2.5 group"
                      >
                        <img
                          src={m.poster_url}
                          alt={m.clean_title}
                          className="w-10 h-14 object-cover rounded-md bg-slate-900 flex-shrink-0"
                        />
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-bold text-white group-hover:text-amber-400 truncate transition-colors">
                            {m.clean_title}
                          </p>
                          <div className="flex items-center gap-2 text-[10px] text-slate-400 mt-1">
                            <span className="text-amber-400 font-semibold">★ {m.bayesian_rating?.toFixed(1)}</span>
                            <span>•</span>
                            <span className="text-emerald-300 font-medium">{m.long_tail_category === 'LONG_TAIL' ? 'Long-Tail' : 'Mid-Tail'}</span>
                          </div>
                        </div>
                        <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-amber-400 group-hover:translate-x-0.5 transition-all flex-shrink-0" />
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-slate-400 p-3 rounded-xl bg-slate-900/50 border border-slate-800/50 w-fit">
              <Sparkles className="w-3.5 h-3.5 text-purple-400 animate-spin" />
              Scouting catalog for verified gems...
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Suggested Prompts */}
        <div className="p-3 border-t border-slate-800/60 bg-slate-950/40">
          <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Try asking:</p>
          <div className="flex flex-wrap gap-1.5">
            {SUGGESTED_PROMPTS.map((p, idx) => (
              <button
                key={idx}
                onClick={() => handleSend(p)}
                className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-900 text-slate-300 hover:text-white hover:bg-slate-800 border border-slate-800 transition-colors text-left"
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {/* Input Bar */}
        <div className="p-3 border-t border-slate-800 bg-slate-900/80">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask for hidden gems, moods, or titles..."
              className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs sm:text-sm text-white placeholder-slate-500 focus:outline-none focus:border-amber-500/70"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="p-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-black font-bold disabled:opacity-40 transition-all flex-shrink-0 shadow-md shadow-amber-500/20"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
