import React, { useState, useEffect } from 'react';
import { Search, SlidersHorizontal, ChevronDown, X, Film, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react';
import MovieCard from '../components/MovieCard';
import { movieService } from '../services/api';

const ALL_GENRES = [
  'Indian', 'Action', 'Adventure', 'Animation', 'Children', 'Comedy', 'Crime', 'Documentary',
  'Drama', 'Fantasy', 'Film-Noir', 'Horror', 'IMAX', 'Musical', 'Mystery',
  'Romance', 'Sci-Fi', 'Thriller', 'War', 'Western'
];

const SORT_OPTIONS = [
  { label: 'Recommended (Balanced Mix)', value: 'recommended' },
  { label: 'Rating (High → Low)', value: 'rating' },
  { label: 'Popularity', value: 'popularity' },
  { label: 'Year (Newest)', value: 'year_desc' },
  { label: 'Year (Oldest)', value: 'year_asc' },
  { label: 'Most Rated', value: 'rating_count' },
];

export default function DiscoverPage({ onSelectMovie }) {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalMovies, setTotalMovies] = useState(0);
  const [totalPages, setTotalPages] = useState(1);

  // Search
  const [query, setQuery] = useState('');
  const [isSearchMode, setIsSearchMode] = useState(false);

  // Filters
  const [filterGenre, setFilterGenre] = useState('');
  const [filterMinRating, setFilterMinRating] = useState(0);
  const [filterMinYear, setFilterMinYear] = useState(1900);
  const [sortBy, setSortBy] = useState('recommended');
  const [page, setPage] = useState(1);
  const [showFilters, setShowFilters] = useState(false);

  const PAGE_SIZE = 40;

  useEffect(() => {
    if (!isSearchMode) {
      loadBrowseResults();
    }
  }, [filterGenre, filterMinRating, filterMinYear, sortBy, page]);

  const loadBrowseResults = async () => {
    setLoading(true);
    try {
      const params = {
        sort: sortBy,
        page: page,
        page_size: PAGE_SIZE,
      };
      if (filterGenre) params.genre = filterGenre;
      if (filterMinRating > 0) params.min_rating = filterMinRating / 2;
      if (filterMinYear > 1900) params.min_year = filterMinYear;

      const res = await movieService.browseCatalog(params);
      setResults(res.data.movies || []);
      setTotalMovies(res.data.total || 0);
      setTotalPages(res.data.total_pages || 1);
    } catch (err) {
      console.error(err);
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) {
      setIsSearchMode(false);
      setPage(1);
      loadBrowseResults();
      return;
    }
    setLoading(true);
    setIsSearchMode(true);
    try {
      const res = await movieService.searchMovies(query.trim(), 40);
      setResults(res.data || []);
      setTotalMovies(res.data?.length || 0);
      setTotalPages(1);
    } catch (err) {
      console.error(err);
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleClearSearch = () => {
    setQuery('');
    setIsSearchMode(false);
    setPage(1);
    loadBrowseResults();
  };

  const handleGenreFilter = (genre) => {
    setFilterGenre(genre === filterGenre ? '' : genre);
    setPage(1);
    setIsSearchMode(false);
  };

  const clearFilters = () => {
    setFilterGenre('');
    setFilterMinRating(0);
    setFilterMinYear(1900);
    setSortBy('recommended');
    setPage(1);
    setIsSearchMode(false);
  };

  const hasActiveFilters = filterGenre || filterMinRating > 0 || filterMinYear > 1900;

  return (
    <div className="space-y-6 pb-16">

      {/* HEADER */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight flex items-center gap-2">
          <Search className="w-6 h-6 text-[#D4A373]" />
          Discover Movies
        </h1>
        <p className="text-sm text-[#737373]">
          Search and explore {totalMovies > 0 ? totalMovies.toLocaleString() : '27,000+'} films with filters and sorting.
        </p>
      </div>

      {/* SEARCH + FILTER BAR */}
      <div className="space-y-3">
        <div className="flex gap-2">
          <form onSubmit={handleSearch} className="flex-1 relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#555]" />
            <input
              type="text"
              placeholder="Search movies by title..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full bg-[#1C1C1C] border border-[#2E2E2E] rounded-lg pl-9 pr-4 py-2.5 text-sm text-[#F5F5F5] placeholder-[#555] focus:outline-none focus:border-[#D4A373]/40"
            />
            {query && (
              <button type="button" onClick={handleClearSearch} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#555] hover:text-[#F5F5F5]">
                <X className="w-4 h-4" />
              </button>
            )}
          </form>

          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium transition-colors ${
              showFilters || hasActiveFilters
                ? 'bg-[#D4A373]/10 border-[#D4A373]/30 text-[#D4A373]'
                : 'bg-[#1C1C1C] border-[#2E2E2E] text-[#A3A3A3] hover:text-[#F5F5F5]'
            }`}
          >
            <SlidersHorizontal className="w-4 h-4" />
            Filters
            {hasActiveFilters && <span className="w-2 h-2 rounded-full bg-[#D4A373]" />}
          </button>
        </div>

        {/* FILTER PANEL */}
        {showFilters && (
          <div className="bg-[#1C1C1C] border border-[#2B2B2B] rounded-xl p-4 space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
              {/* Genre */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">Genre</label>
                <div className="relative">
                  <select value={filterGenre} onChange={(e) => { setFilterGenre(e.target.value); setPage(1); setIsSearchMode(false); }}
                    className="w-full bg-[#141414] border border-[#333] rounded-lg px-3 py-2 text-sm text-[#F5F5F5] focus:outline-none appearance-none cursor-pointer">
                    <option value="">All Genres</option>
                    {ALL_GENRES.map(g => <option key={g} value={g}>{g}</option>)}
                  </select>
                  <ChevronDown className="w-4 h-4 absolute right-2.5 top-1/2 -translate-y-1/2 text-[#555] pointer-events-none" />
                </div>
              </div>

              {/* Min Rating */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">
                  Min Rating: <span className="text-[#D4A373]">{filterMinRating > 0 ? `★ ${filterMinRating.toFixed(1)}/10` : 'Any'}</span>
                </label>
                <input type="range" min="0" max="10" step="0.5" value={filterMinRating}
                  onChange={(e) => { setFilterMinRating(parseFloat(e.target.value)); setPage(1); setIsSearchMode(false); }}
                  className="w-full accent-[#D4A373] cursor-pointer" />
              </div>

              {/* From Year */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">
                  From Year: <span className="text-[#D4A373]">{filterMinYear > 1900 ? filterMinYear : 'Any'}</span>
                </label>
                <input type="range" min="1900" max="2024" step="5" value={filterMinYear}
                  onChange={(e) => { setFilterMinYear(parseInt(e.target.value)); setPage(1); setIsSearchMode(false); }}
                  className="w-full accent-[#D4A373] cursor-pointer" />
              </div>

              {/* Sort */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider flex items-center gap-1">
                  <ArrowUpDown className="w-3 h-3" /> Sort By
                </label>
                <div className="relative">
                  <select value={sortBy} onChange={(e) => { setSortBy(e.target.value); setPage(1); setIsSearchMode(false); }}
                    className="w-full bg-[#141414] border border-[#333] rounded-lg px-3 py-2 text-sm text-[#F5F5F5] focus:outline-none appearance-none cursor-pointer">
                    {SORT_OPTIONS.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                  </select>
                  <ChevronDown className="w-4 h-4 absolute right-2.5 top-1/2 -translate-y-1/2 text-[#555] pointer-events-none" />
                </div>
              </div>
            </div>

            {hasActiveFilters && (
              <div className="pt-2 border-t border-[#262626] flex justify-end">
                <button onClick={clearFilters} className="text-xs text-[#737373] hover:text-[#F5F5F5] flex items-center gap-1">
                  <X className="w-3.5 h-3.5" /> Clear all
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* QUICK GENRE PILLS */}
      <div className="flex flex-wrap gap-2">
        {ALL_GENRES.slice(0, 12).map((g) => (
          <button key={g} onClick={() => handleGenreFilter(g)}
            className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
              filterGenre === g ? 'bg-[#D4A373] text-[#141414] font-bold' : 'bg-[#1C1C1C] border border-[#2B2B2B] text-[#A3A3A3] hover:text-[#F5F5F5] hover:border-[#444]'
            }`}>
            {g}
          </button>
        ))}
      </div>

      {/* RESULTS COUNT */}
      <div className="flex items-center justify-between">
        <p className="text-xs text-[#737373]">
          {loading ? 'Loading...' : isSearchMode
            ? `${results.length} results for "${query}"`
            : `${totalMovies.toLocaleString()} films${filterGenre ? ` in ${filterGenre}` : ''} · Page ${page} of ${totalPages}`}
        </p>
      </div>

      {/* MOVIE GRID */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {[...Array(10)].map((_, i) => <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-lg animate-pulse" />)}
        </div>
      ) : results.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {results.map((m) => <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />)}
        </div>
      ) : (
        <div className="p-16 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B]">
          <Film className="w-10 h-10 text-[#333] mx-auto mb-3" />
          <p className="text-sm font-semibold text-[#F5F5F5]">No movies found</p>
          <p className="text-xs text-[#737373] mt-1">Try adjusting your search or filters.</p>
        </div>
      )}

      {/* PAGINATION */}
      {!isSearchMode && totalPages > 1 && (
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
