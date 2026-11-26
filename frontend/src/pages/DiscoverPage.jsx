import React, { useState, useEffect, useRef } from 'react';
import { Search, SlidersHorizontal, ChevronDown, X, Star, Film, ArrowUpDown } from 'lucide-react';
import MovieCard from '../components/MovieCard';
import { movieService } from '../services/api';

const GENRES = [
  'Action', 'Adventure', 'Animation', 'Comedy', 'Crime', 'Documentary',
  'Drama', 'Fantasy', 'Film-Noir', 'Horror', 'Mystery', 'Romance',
  'Sci-Fi', 'Thriller', 'War', 'Western', 'Musical', 'Children'
];

const SORT_OPTIONS = [
  { label: 'Rating (High → Low)', value: 'rating_desc' },
  { label: 'Rating (Low → High)', value: 'rating_asc' },
  { label: 'Popularity (High → Low)', value: 'popularity_desc' },
  { label: 'Popularity (Low → High)', value: 'popularity_asc' },
  { label: 'Year (Newest)', value: 'year_desc' },
  { label: 'Year (Oldest)', value: 'year_asc' },
];

export default function DiscoverPage({ onSelectMovie }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  // Filters
  const [filterGenre, setFilterGenre] = useState('');
  const [filterMinRating, setFilterMinRating] = useState(0);
  const [filterMinYear, setFilterMinYear] = useState(1900);
  const [filterMaxYear, setFilterMaxYear] = useState(2024);
  const [sortBy, setSortBy] = useState('rating_desc');
  const [showFilters, setShowFilters] = useState(false);

  const inputRef = useRef(null);

  // Load initial browse results when page mounts
  useEffect(() => {
    loadBrowseResults('');
  }, []);

  const loadBrowseResults = async (q) => {
    setLoading(true);
    try {
      if (q.trim()) {
        const res = await movieService.searchMovies(q.trim());
        setResults(res.data || []);
      } else {
        // Load a broad set - search for empty to get popular items, or fetch genre browse
        const genreToUse = filterGenre || 'Drama';
        const res = await movieService.getByGenre(genreToUse, 30);
        setResults(res.data || []);
      }
    } catch (err) {
      console.error(err);
      setResults([]);
    } finally {
      setLoading(false);
      setHasSearched(true);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    loadBrowseResults(query);
  };

  const handleQueryChange = (e) => {
    const val = e.target.value;
    setQuery(val);
    if (!val.trim()) {
      loadBrowseResults('');
    }
  };

  const handleGenreFilter = async (genre) => {
    setFilterGenre(genre);
    setLoading(true);
    try {
      const res = await movieService.getByGenre(genre || 'Drama', 30);
      setResults(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const clearFilters = () => {
    setFilterGenre('');
    setFilterMinRating(0);
    setFilterMinYear(1900);
    setFilterMaxYear(2024);
    setSortBy('rating_desc');
    loadBrowseResults('');
  };

  // Client-side filter + sort on current results
  const filteredResults = results
    .filter(m => {
      if (filterMinRating > 0) {
        const r = m.bayesian_rating || m.avg_rating || 0;
        if (r < filterMinRating) return false;
      }
      if (filterMinYear > 1900 && m.year && m.year < filterMinYear) return false;
      if (filterMaxYear < 2024 && m.year && m.year > filterMaxYear) return false;
      return true;
    })
    .sort((a, b) => {
      switch (sortBy) {
        case 'rating_desc': return (b.bayesian_rating || 0) - (a.bayesian_rating || 0);
        case 'rating_asc': return (a.bayesian_rating || 0) - (b.bayesian_rating || 0);
        case 'popularity_desc': return (b.popularity_score || 0) - (a.popularity_score || 0);
        case 'popularity_asc': return (a.popularity_score || 0) - (b.popularity_score || 0);
        case 'year_desc': return (b.year || 0) - (a.year || 0);
        case 'year_asc': return (a.year || 0) - (b.year || 0);
        default: return 0;
      }
    });

  const hasActiveFilters = filterGenre || filterMinRating > 0 || filterMinYear > 1900 || filterMaxYear < 2024;

  return (
    <div className="space-y-6 pb-16 animate-fade-in">

      {/* PAGE HEADER */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-[#F5F5F5] tracking-tight flex items-center gap-2">
          <Search className="w-6 h-6 text-[#D4A373]" />
          Discover Movies
        </h1>
        <p className="text-sm text-[#737373]">Search and explore the full MovieLens catalogue with filters and sorting.</p>
      </div>

      {/* SEARCH + FILTER BAR */}
      <div className="space-y-3">
        <div className="flex gap-2">
          <form onSubmit={handleSearch} className="flex-1 relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#737373]" />
            <input
              ref={inputRef}
              type="text"
              placeholder="Search movies by title..."
              value={query}
              onChange={handleQueryChange}
              className="w-full bg-[#1C1C1C] border border-[#2E2E2E] rounded-lg pl-9 pr-4 py-2.5 text-sm text-[#F5F5F5] placeholder-[#555555] focus:outline-none focus:border-[#D4A373]/40 transition-colors"
            />
            {query && (
              <button
                type="button"
                onClick={() => { setQuery(''); loadBrowseResults(''); }}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#737373] hover:text-[#F5F5F5]"
              >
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
            {hasActiveFilters && (
              <span className="w-2 h-2 rounded-full bg-[#D4A373] flex-shrink-0" />
            )}
          </button>
        </div>

        {/* FILTER PANEL */}
        {showFilters && (
          <div className="bg-[#1C1C1C] border border-[#2B2B2B] rounded-xl p-4 space-y-5 animate-fade-in">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">

              {/* Genre Filter */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">Genre</label>
                <div className="relative">
                  <select
                    value={filterGenre}
                    onChange={(e) => handleGenreFilter(e.target.value)}
                    className="w-full bg-[#141414] border border-[#333333] rounded-lg px-3 py-2 text-sm text-[#F5F5F5] focus:outline-none focus:border-[#D4A373]/40 appearance-none cursor-pointer"
                  >
                    <option value="">All Genres</option>
                    {GENRES.map(g => <option key={g} value={g}>{g}</option>)}
                  </select>
                  <ChevronDown className="w-4 h-4 absolute right-2.5 top-1/2 -translate-y-1/2 text-[#737373] pointer-events-none" />
                </div>
              </div>

              {/* Min Rating Filter */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">
                  Min Rating: <span className="text-[#D4A373]">{filterMinRating > 0 ? `★ ${filterMinRating.toFixed(1)}` : 'Any'}</span>
                </label>
                <input
                  type="range"
                  min="0"
                  max="5"
                  step="0.5"
                  value={filterMinRating}
                  onChange={(e) => setFilterMinRating(parseFloat(e.target.value))}
                  className="w-full accent-[#D4A373] cursor-pointer"
                />
                <div className="flex justify-between text-[10px] text-[#555555]">
                  <span>Any</span>
                  <span>★ 5.0</span>
                </div>
              </div>

              {/* Year Range */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider">
                  From Year: <span className="text-[#D4A373]">{filterMinYear > 1900 ? filterMinYear : 'Any'}</span>
                </label>
                <input
                  type="range"
                  min="1920"
                  max="2024"
                  step="5"
                  value={filterMinYear}
                  onChange={(e) => setFilterMinYear(parseInt(e.target.value))}
                  className="w-full accent-[#D4A373] cursor-pointer"
                />
                <div className="flex justify-between text-[10px] text-[#555555]">
                  <span>1920</span>
                  <span>2024</span>
                </div>
              </div>

              {/* Sort */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-[#A3A3A3] uppercase tracking-wider flex items-center gap-1">
                  <ArrowUpDown className="w-3 h-3" /> Sort By
                </label>
                <div className="relative">
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="w-full bg-[#141414] border border-[#333333] rounded-lg px-3 py-2 text-sm text-[#F5F5F5] focus:outline-none focus:border-[#D4A373]/40 appearance-none cursor-pointer"
                  >
                    {SORT_OPTIONS.map(opt => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                  <ChevronDown className="w-4 h-4 absolute right-2.5 top-1/2 -translate-y-1/2 text-[#737373] pointer-events-none" />
                </div>
              </div>
            </div>

            {hasActiveFilters && (
              <div className="pt-2 border-t border-[#262626] flex justify-end">
                <button
                  onClick={clearFilters}
                  className="text-xs text-[#737373] hover:text-[#F5F5F5] flex items-center gap-1 transition-colors"
                >
                  <X className="w-3.5 h-3.5" />
                  Clear all filters
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* GENRE QUICK PILLS */}
      <div className="flex flex-wrap gap-2">
        {GENRES.slice(0, 10).map((g) => (
          <button
            key={g}
            onClick={() => handleGenreFilter(filterGenre === g ? '' : g)}
            className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
              filterGenre === g
                ? 'bg-[#D4A373] text-[#141414] font-bold'
                : 'bg-[#1C1C1C] border border-[#2B2B2B] text-[#A3A3A3] hover:text-[#F5F5F5] hover:border-[#444444]'
            }`}
          >
            {g}
          </button>
        ))}
      </div>

      {/* RESULTS */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-xs text-[#737373]">
            {loading ? 'Loading...' : `${filteredResults.length} films found${filterGenre ? ` in ${filterGenre}` : ''}${query ? ` for "${query}"` : ''}`}
          </p>
        </div>

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {[...Array(10)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-xl animate-pulse" />
            ))}
          </div>
        ) : filteredResults.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {filteredResults.map((m) => (
              <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />
            ))}
          </div>
        ) : (
          <div className="p-16 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B]">
            <Film className="w-10 h-10 text-[#333333] mx-auto mb-3" />
            <p className="text-sm font-semibold text-[#F5F5F5]">No movies found</p>
            <p className="text-xs text-[#737373] mt-1">Try adjusting your search query or filters.</p>
          </div>
        )}
      </div>
    </div>
  );
}
