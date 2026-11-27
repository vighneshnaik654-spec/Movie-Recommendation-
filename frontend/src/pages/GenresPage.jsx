import React, { useState, useEffect } from 'react';
import { ChevronRight, Film, Sparkles } from 'lucide-react';
import { movieService } from '../services/api';

const GENRE_CONFIG = {
  'Action': { emoji: '⚡', color: '#EF4444', desc: 'High-octane thrills and explosive adventures' },
  'Adventure': { emoji: '🗺️', color: '#F97316', desc: 'Epic journeys and daring explorations' },
  'Animation': { emoji: '✨', color: '#8B5CF6', desc: 'Animated worlds for all ages' },
  'Children': { emoji: '🌟', color: '#059669', desc: 'Family-friendly adventures and tales' },
  'Comedy': { emoji: '😄', color: '#EAB308', desc: 'Laugh-out-loud humor and wit' },
  'Crime': { emoji: '🔫', color: '#6B7280', desc: 'Heists, detectives, and the underworld' },
  'Documentary': { emoji: '📽️', color: '#14B8A6', desc: 'Real stories that change perspectives' },
  'Drama': { emoji: '🎭', color: '#6366F1', desc: 'Powerful human stories and emotions' },
  'Fantasy': { emoji: '🐉', color: '#10B981', desc: 'Magical worlds beyond imagination' },
  'Film-Noir': { emoji: '🌑', color: '#374151', desc: 'Dark shadows and moral ambiguity' },
  'Horror': { emoji: '👻', color: '#DC2626', desc: 'Fear, dread, and the unknown' },
  'IMAX': { emoji: '🎬', color: '#1D4ED8', desc: 'Immersive large-format cinema' },
  'Indian': { emoji: '🇮🇳', color: '#FF9933', desc: 'Bollywood, regional & acclaimed Indian cinema' },
  'Musical': { emoji: '🎵', color: '#DB2777', desc: 'Stories told through music and song' },
  'Mystery': { emoji: '🔍', color: '#7C3AED', desc: 'Puzzles, secrets, and revelations' },
  'Romance': { emoji: '❤️', color: '#EC4899', desc: 'Love stories that endure time' },
  'Sci-Fi': { emoji: '🚀', color: '#3B82F6', desc: 'The future, space, and technology' },
  'Thriller': { emoji: '😰', color: '#D97706', desc: 'Edge-of-your-seat suspense' },
  'War': { emoji: '⚔️', color: '#92400E', desc: 'Conflict, courage, and sacrifice' },
  'Western': { emoji: '🤠', color: '#B45309', desc: 'The wild frontier and its legends' },
};

export default function GenresPage({ onSelectGenre }) {
  const [genres, setGenres] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    movieService.getGenres().then(res => {
      setGenres(res.data || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  // Top 3 genres by count for the featured row
  const featured = genres.slice(0, 3);
  const remaining = genres.slice(3);

  return (
    <div className="space-y-8 pb-16">

      {/* HEADER */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight flex items-center gap-2">
          <Film className="w-6 h-6 text-[#D4A373]" />
          Browse by Genre
        </h1>
        <p className="text-sm text-[#737373]">
          Explore {genres.length > 0 ? genres.length : ''} cinematic categories — from noir to sci-fi, comedy to documentary.
        </p>
      </div>

      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
          {[...Array(10)].map((_, i) => <div key={i} className="h-28 bg-[#1C1C1C] rounded-xl animate-pulse" />)}
        </div>
      ) : (
        <>
          {/* FEATURED: Top 3 genres */}
          {featured.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {featured.map((g) => {
                const cfg = GENRE_CONFIG[g.name] || { emoji: '🎬', color: '#D4A373', desc: 'Cinema' };
                return (
                  <button key={g.name} onClick={() => onSelectGenre(g.name)}
                    className="group relative rounded-xl overflow-hidden h-32 text-left transition-transform hover:scale-[1.02] focus:outline-none"
                    style={{ background: `linear-gradient(135deg, ${cfg.color}18 0%, #1a1a1a 100%)` }}>
                    <div className="absolute inset-0 rounded-xl border opacity-40 group-hover:opacity-80 transition-opacity" style={{ borderColor: cfg.color }} />
                    <div className="absolute inset-0 p-5 flex flex-col justify-between">
                      <div className="flex items-center justify-between">
                        <span className="text-2xl">{cfg.emoji}</span>
                        <span className="text-[11px] text-[#737373] font-medium">{g.count.toLocaleString()} films</span>
                      </div>
                      <div>
                        <h3 className="text-lg font-bold text-[#F5F5F5] group-hover:text-white">{g.name}</h3>
                        <p className="text-xs text-[#888] mt-0.5">{cfg.desc}</p>
                      </div>
                    </div>
                    <div className="absolute bottom-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity">
                      <ChevronRight className="w-5 h-5" style={{ color: cfg.color }} />
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {/* ALL GENRES GRID */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <Sparkles className="w-4 h-4 text-[#D4A373]" />
              <h2 className="text-sm font-semibold text-[#A3A3A3] uppercase tracking-wider">All Genres</h2>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
              {remaining.map((g) => {
                const cfg = GENRE_CONFIG[g.name] || { emoji: '🎬', color: '#D4A373', desc: 'Cinema' };
                return (
                  <button key={g.name} onClick={() => onSelectGenre(g.name)}
                    className="group bg-[#1C1C1C] border border-[#2B2B2B] rounded-xl p-4 text-left transition-all hover:border-[#444] hover:bg-[#222] focus:outline-none">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xl">{cfg.emoji}</span>
                        <span className="text-[10px] text-[#555] font-medium">{g.count.toLocaleString()}</span>
                      </div>
                      <div>
                        <h3 className="text-sm font-bold text-[#F5F5F5] group-hover:text-white">{g.name}</h3>
                        <p className="text-[11px] text-[#555] mt-0.5 leading-snug line-clamp-2 group-hover:text-[#888]">{cfg.desc}</p>
                      </div>
                      <div className="flex items-center gap-1 text-[11px] font-medium text-[#444] group-hover:text-[#D4A373] transition-colors">
                        Explore <ChevronRight className="w-3 h-3" />
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
