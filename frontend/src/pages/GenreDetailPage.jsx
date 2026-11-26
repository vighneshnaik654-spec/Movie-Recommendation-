import React, { useState, useEffect } from 'react';
import { ArrowLeft, Film, Star, SlidersHorizontal, ChevronDown, X } from 'lucide-react';
import MovieCard from '../components/MovieCard';
import { movieService } from '../services/api';

const SORT_OPTIONS = [
  { label: 'Rating (High → Low)', value: 'rating_desc' },
  { label: 'Rating (Low → High)', value: 'rating_asc' },
  { label: 'Popularity (High → Low)', value: 'popularity_desc' },
  { label: 'Year (Newest)', value: 'year_desc' },
  { label: 'Year (Oldest)', value: 'year_asc' },
];

// Map genre names to emojis
const GENRE_EMOJI = {
  Action: '⚡', Adventure: '🗺️', Animation: '✨', Comedy: '😄', Crime: '🔫',
  Documentary: '📽️', Drama: '🎭', Fantasy: '🐉', 'Film-Noir': '🌑',
  Horror: '👻', Mystery: '🔍', Romance: '❤️', 'Sci-Fi': '🚀', Thriller: '😰',
  War: '⚔️', Western: '🤠', Musical: '🎵', Children: '🌟',
};

export default function GenreDetailPage({ genre, onBack, onSelectMovie }) {
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sortBy, setSortBy] = useState('rating_desc');
  const [minRating, setMinRating] = useState(0);
  const [showSort, setShowSort] = useState(false);

  useEffect(() => {
    if (!genre) return;
    setLoading(true);
    movieService.getByGenre(genre, 30)
      .then((res) => setMovies(res.data || []))
      .catch(() => setMovies([]))
      .finally(() => setLoading(false));
  }, [genre]);

  const displayedMovies = movies
    .filter(m => {
      if (minRating > 0) {
        const r = m.bayesian_rating || m.avg_rating || 0;
        if (r < minRating) return false;
      }
      return true;
    })
    .sort((a, b) => {
      switch (sortBy) {
        case 'rating_desc': return (b.bayesian_rating || 0) - (a.bayesian_rating || 0);
        case 'rating_asc': return (a.bayesian_rating || 0) - (b.bayesian_rating || 0);
        case 'popularity_desc': return (b.popularity_score || 0) - (a.popularity_score || 0);
        case 'year_desc': return (b.year || 0) - (a.year || 0);
        case 'year_asc': return (a.year || 0) - (b.year || 0);
        default: return 0;
      }
    });

  const emoji = GENRE_EMOJI[genre] || '🎬';

  return (
    <div className="space-y-6 pb-16 animate-fade-in">

      {/* BACK + HEADER */}
      <div className="space-y-4">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-sm text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Genres
        </button>

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <span className="text-3xl">{emoji}</span>
              <div>
                <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight">{genre}</h1>
                <p className="text-xs text-[#737373]">
                  {loading ? 'Loading films...' : `${displayedMovies.length} films found`}
                </p>
              </div>
            </div>
          </div>

          {/* Sort + Filter Row */}
          <div className="flex items-center gap-2">
            {/* Min Rating Quick Filter */}
            <div className="flex items-center gap-2 bg-[#1C1C1C] border border-[#2B2B2B] rounded-lg px-3 py-2">
              <Star className="w-3.5 h-3.5 text-[#D4A373]" />
              <span className="text-xs text-[#A3A3A3]">Min:</span>
              <select
                value={minRating}
                onChange={(e) => setMinRating(parseFloat(e.target.value))}
                className="bg-transparent text-xs text-[#F5F5F5] focus:outline-none cursor-pointer"
              >
                <option value={0}>Any</option>
                <option value={3.0}>3.0+</option>
                <option value={3.5}>3.5+</option>
                <option value={4.0}>4.0+</option>
                <option value={4.5}>4.5+</option>
              </select>
            </div>

            {/* Sort Dropdown */}
            <div className="relative">
              <button
                onClick={() => setShowSort(!showSort)}
                className="flex items-center gap-2 bg-[#1C1C1C] border border-[#2B2B2B] rounded-lg px-3 py-2 text-xs text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors"
              >
                <SlidersHorizontal className="w-3.5 h-3.5" />
                {SORT_OPTIONS.find(o => o.value === sortBy)?.label || 'Sort'}
                <ChevronDown className="w-3 h-3" />
              </button>

              {showSort && (
                <div className="absolute right-0 top-full mt-1 w-48 bg-[#1C1C1C] border border-[#333333] rounded-lg shadow-xl overflow-hidden z-20">
                  {SORT_OPTIONS.map(opt => (
                    <button
                      key={opt.value}
                      onClick={() => { setSortBy(opt.value); setShowSort(false); }}
                      className={`w-full text-left px-4 py-2.5 text-xs transition-colors ${
                        sortBy === opt.value
                          ? 'text-[#D4A373] bg-[#D4A373]/10'
                          : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#262626]'
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* MOVIES GRID */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {[...Array(10)].map((_, i) => (
            <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-xl animate-pulse" />
          ))}
        </div>
      ) : displayedMovies.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {displayedMovies.map((m) => (
            <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />
          ))}
        </div>
      ) : (
        <div className="p-16 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B]">
          <Film className="w-10 h-10 text-[#333333] mx-auto mb-3" />
          <p className="text-sm font-semibold text-[#F5F5F5]">No movies match your filters</p>
          <p className="text-xs text-[#737373] mt-1">Try lowering the minimum rating.</p>
          {minRating > 0 && (
            <button
              onClick={() => setMinRating(0)}
              className="mt-3 text-xs text-[#D4A373] hover:underline"
            >
              Clear rating filter
            </button>
          )}
        </div>
      )}
    </div>
  );
}
