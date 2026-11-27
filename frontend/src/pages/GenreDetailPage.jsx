import React, { useState, useEffect } from 'react';
import { ArrowLeft, Film, Star, SlidersHorizontal, ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react';
import MovieCard from '../components/MovieCard';
import { movieService } from '../services/api';

const SORT_OPTIONS = [
  { label: 'Recommended (Balanced Mix)', value: 'recommended' },
  { label: 'Rating (High → Low)', value: 'rating' },
  { label: 'Popularity', value: 'popularity' },
  { label: 'Year (Newest)', value: 'year_desc' },
  { label: 'Year (Oldest)', value: 'year_asc' },
  { label: 'Most Rated', value: 'rating_count' },
];

const GENRE_EMOJI = {
  Action: '⚡', Adventure: '🗺️', Animation: '✨', Children: '🌟', Comedy: '😄', Crime: '🔫',
  Documentary: '📽️', Drama: '🎭', Fantasy: '🐉', 'Film-Noir': '🌑', Horror: '👻', IMAX: '🎬', Indian: '🇮🇳',
  Musical: '🎵', Mystery: '🔍', Romance: '❤️', 'Sci-Fi': '🚀', Thriller: '😰', War: '⚔️', Western: '🤠',
};

export default function GenreDetailPage({ genre, onBack, onSelectMovie }) {
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalMovies, setTotalMovies] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [sortBy, setSortBy] = useState('recommended');
  const [minRating, setMinRating] = useState(0);
  const [page, setPage] = useState(1);
  const [showSort, setShowSort] = useState(false);

  const PAGE_SIZE = 40;

  useEffect(() => {
    if (!genre) return;
    loadMovies();
  }, [genre, sortBy, minRating, page]);

  const loadMovies = async () => {
    setLoading(true);
    try {
      const res = await movieService.browseGenre(genre, {
        sort: sortBy,
        min_rating: minRating / 2,
        page: page,
        page_size: PAGE_SIZE
      });
      setMovies(res.data.movies || []);
      setTotalMovies(res.data.total || 0);
      setTotalPages(res.data.total_pages || 1);
    } catch {
      setMovies([]);
    } finally {
      setLoading(false);
    }
  };

  const emoji = GENRE_EMOJI[genre] || '🎬';

  return (
    <div className="space-y-6 pb-16">

      {/* BACK + HEADER */}
      <div className="space-y-4">
        <button onClick={onBack} className="flex items-center gap-2 text-sm text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to Genres
        </button>

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="text-3xl">{emoji}</span>
            <div>
              <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight">{genre}</h1>
              <p className="text-xs text-[#737373]">{loading ? 'Loading...' : `${totalMovies.toLocaleString()} films · Page ${page} of ${totalPages}`}</p>
            </div>
          </div>

          {/* Controls */}
          <div className="flex items-center gap-2">
            {/* Min Rating */}
            <div className="flex items-center gap-2 bg-[#1C1C1C] border border-[#2B2B2B] rounded-lg px-3 py-2">
              <Star className="w-3.5 h-3.5 text-[#D4A373]" />
              <span className="text-xs text-[#A3A3A3]">Min:</span>
              <select value={minRating} onChange={(e) => { setMinRating(parseFloat(e.target.value)); setPage(1); }}
                className="bg-transparent text-xs text-[#F5F5F5] focus:outline-none cursor-pointer">
                <option value={0}>Any</option>
                <option value={6.0}>6.0+ /10</option>
                <option value={7.0}>7.0+ /10</option>
                <option value={8.0}>8.0+ /10</option>
                <option value={9.0}>9.0+ /10</option>
              </select>
            </div>

            {/* Sort */}
            <div className="relative">
              <button onClick={() => setShowSort(!showSort)}
                className="flex items-center gap-2 bg-[#1C1C1C] border border-[#2B2B2B] rounded-lg px-3 py-2 text-xs text-[#A3A3A3] hover:text-[#F5F5F5]">
                <SlidersHorizontal className="w-3.5 h-3.5" />
                {SORT_OPTIONS.find(o => o.value === sortBy)?.label || 'Sort'}
                <ChevronDown className="w-3 h-3" />
              </button>
              {showSort && (
                <div className="absolute right-0 top-full mt-1 w-48 bg-[#1C1C1C] border border-[#333] rounded-lg shadow-xl overflow-hidden z-20">
                  {SORT_OPTIONS.map(opt => (
                    <button key={opt.value} onClick={() => { setSortBy(opt.value); setShowSort(false); setPage(1); }}
                      className={`w-full text-left px-4 py-2.5 text-xs transition-colors ${
                        sortBy === opt.value ? 'text-[#D4A373] bg-[#D4A373]/10' : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#262626]'
                      }`}>
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* MOVIE GRID */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {[...Array(10)].map((_, i) => <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-lg animate-pulse" />)}
        </div>
      ) : movies.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {movies.map((m) => <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />)}
        </div>
      ) : (
        <div className="p-16 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B]">
          <Film className="w-10 h-10 text-[#333] mx-auto mb-3" />
          <p className="text-sm font-semibold text-[#F5F5F5]">No movies match your filters</p>
          {minRating > 0 && (
            <button onClick={() => setMinRating(0)} className="mt-3 text-xs text-[#D4A373] hover:underline">Clear rating filter</button>
          )}
        </div>
      )}

      {/* PAGINATION */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-4">
          <button disabled={page <= 1} onClick={() => setPage(p => Math.max(1, p - 1))}
            className="px-4 py-2 rounded-lg bg-[#1C1C1C] border border-[#2B2B2B] text-sm text-[#A3A3A3] hover:text-[#F5F5F5] disabled:opacity-30 disabled:cursor-not-allowed flex items-center gap-1">
            <ChevronLeft className="w-4 h-4" /> Previous
          </button>
          <span className="text-sm text-[#737373]">
            Page <span className="text-[#F5F5F5] font-semibold">{page}</span> of {totalPages}
          </span>
          <button disabled={page >= totalPages} onClick={() => setPage(p => Math.min(totalPages, p + 1))}
            className="px-4 py-2 rounded-lg bg-[#1C1C1C] border border-[#2B2B2B] text-sm text-[#A3A3A3] hover:text-[#F5F5F5] disabled:opacity-30 disabled:cursor-not-allowed flex items-center gap-1">
            Next <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
