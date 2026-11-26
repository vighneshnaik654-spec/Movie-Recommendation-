import React, { useState } from 'react';
import { ChevronRight, Film, Sparkles } from 'lucide-react';

const ALL_GENRES = [
  { name: 'Action', emoji: '⚡', description: 'High-octane thrills and explosive adventures', color: '#EF4444' },
  { name: 'Adventure', emoji: '🗺️', description: 'Epic journeys and daring explorations', color: '#F97316' },
  { name: 'Animation', emoji: '✨', description: 'Animated worlds for all ages', color: '#8B5CF6' },
  { name: 'Comedy', emoji: '😄', description: 'Laugh-out-loud humor and wit', color: '#EAB308' },
  { name: 'Crime', emoji: '🔫', description: 'Heists, detectives, and the underworld', color: '#6B7280' },
  { name: 'Documentary', emoji: '📽️', description: 'Real stories that change perspectives', color: '#14B8A6' },
  { name: 'Drama', emoji: '🎭', description: 'Powerful human stories and emotions', color: '#6366F1' },
  { name: 'Fantasy', emoji: '🐉', description: 'Magical worlds beyond imagination', color: '#10B981' },
  { name: 'Film-Noir', emoji: '🌑', description: 'Dark shadows and moral ambiguity', color: '#374151' },
  { name: 'Horror', emoji: '👻', description: 'Fear, dread, and the unknown', color: '#DC2626' },
  { name: 'Mystery', emoji: '🔍', description: 'Puzzles, secrets, and revelations', color: '#7C3AED' },
  { name: 'Romance', emoji: '❤️', description: 'Love stories that endure time', color: '#EC4899' },
  { name: 'Sci-Fi', emoji: '🚀', description: 'The future, space, and technology', color: '#3B82F6' },
  { name: 'Thriller', emoji: '😰', description: 'Edge-of-your-seat suspense', color: '#D97706' },
  { name: 'War', emoji: '⚔️', description: 'Conflict, courage, and sacrifice', color: '#92400E' },
  { name: 'Western', emoji: '🤠', description: 'The wild frontier and its legends', color: '#B45309' },
  { name: 'Musical', emoji: '🎵', description: 'Stories told through music and song', color: '#DB2777' },
  { name: 'Children', emoji: '🌟', description: 'Family-friendly adventures and tales', color: '#059669' },
];

export default function GenresPage({ onSelectGenre }) {
  const [hoveredGenre, setHoveredGenre] = useState(null);

  return (
    <div className="space-y-8 pb-16 animate-fade-in">

      {/* HEADER */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight flex items-center gap-2">
          <Film className="w-6 h-6 text-[#D4A373]" />
          Browse by Genre
        </h1>
        <p className="text-sm text-[#737373]">
          Explore {ALL_GENRES.length} distinct cinematic categories — from noir to sci-fi, comedy to documentary.
        </p>
      </div>

      {/* FEATURED ROW: Top 3 genres */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {ALL_GENRES.slice(0, 3).map((genre) => (
          <button
            key={genre.name}
            onClick={() => onSelectGenre(genre.name)}
            className="group relative rounded-2xl overflow-hidden h-32 text-left transition-transform hover:scale-[1.02] focus:outline-none"
            style={{ background: `linear-gradient(135deg, ${genre.color}22 0%, #1a1a1a 100%)`, borderColor: `${genre.color}33` }}
          >
            <div
              className="absolute inset-0 rounded-2xl border opacity-50 group-hover:opacity-100 transition-opacity"
              style={{ borderColor: genre.color }}
            />
            <div className="absolute inset-0 p-5 flex flex-col justify-between">
              <span className="text-3xl">{genre.emoji}</span>
              <div>
                <h3 className="text-lg font-bold text-[#F5F5F5] group-hover:text-white">{genre.name}</h3>
                <p className="text-xs text-[#A3A3A3] mt-0.5 leading-snug">{genre.description}</p>
              </div>
            </div>
            <div className="absolute bottom-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity">
              <ChevronRight className="w-5 h-5" style={{ color: genre.color }} />
            </div>
          </button>
        ))}
      </div>

      {/* MAIN GENRE GRID */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <Sparkles className="w-4 h-4 text-[#D4A373]" />
          <h2 className="text-sm font-semibold text-[#A3A3A3] uppercase tracking-wider">All Genres</h2>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
          {ALL_GENRES.slice(3).map((genre) => (
            <button
              key={genre.name}
              onClick={() => onSelectGenre(genre.name)}
              onMouseEnter={() => setHoveredGenre(genre.name)}
              onMouseLeave={() => setHoveredGenre(null)}
              className="group relative bg-[#1C1C1C] border border-[#2B2B2B] rounded-xl p-4 text-left transition-all duration-200 hover:border-[#444444] hover:bg-[#222222] focus:outline-none"
            >
              <div
                className="absolute inset-0 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity"
                style={{ background: `linear-gradient(135deg, ${genre.color}08 0%, transparent 100%)` }}
              />
              <div className="relative z-10 space-y-2">
                <span className="text-2xl block">{genre.emoji}</span>
                <div>
                  <h3 className="text-sm font-bold text-[#F5F5F5] group-hover:text-white transition-colors">
                    {genre.name}
                  </h3>
                  <p className="text-[11px] text-[#737373] mt-0.5 leading-snug line-clamp-2 group-hover:text-[#A3A3A3] transition-colors">
                    {genre.description}
                  </p>
                </div>
                <div className="flex items-center gap-1 text-[11px] font-medium transition-colors" style={{ color: hoveredGenre === genre.name ? genre.color : '#555555' }}>
                  Explore <ChevronRight className="w-3 h-3" />
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
