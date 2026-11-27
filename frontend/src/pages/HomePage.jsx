import React, { useState, useEffect, useCallback } from 'react';
import { Search, ChevronRight, RefreshCw, Sliders, Sparkles, TrendingUp, Film } from 'lucide-react';
import MovieCard from '../components/MovieCard';
import { movieService } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function HomePage({ onSelectMovie, onOpenOnboarding }) {
  const { activeGenres } = useAuth();

  const [recommendations, setRecommendations] = useState([]);
  const [heroSearch, setHeroSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState('All');
  const [searchResults, setSearchResults] = useState(null);
  const [catalogStats, setCatalogStats] = useState(null);

  const GENRE_FILTERS = ['All', ...activeGenres.slice(0, 6), 'Comedy', 'Horror'].filter((v, i, a) => a.indexOf(v) === i).slice(0, 8);

  const loadFeed = useCallback(async () => {
    setLoading(true);
    setSearchResults(null);
    setActiveFilter('All');
    try {
      const [feedRes, statsRes] = await Promise.all([
        movieService.getRecommendationFeed({ genres: activeGenres.join(','), count: 20 }),
        movieService.getCatalogStats().catch(() => ({ data: null }))
      ]);
      const data = feedRes.data;
      setRecommendations(data.recommendations || data.mixed_feed || []);
      if (statsRes.data) setCatalogStats(statsRes.data);
    } catch (err) {
      console.error('Failed to load feed:', err);
    } finally {
      setLoading(false);
    }
  }, [activeGenres]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const handleHeroSearch = (e) => {
    e.preventDefault();
    if (!heroSearch.trim()) return;
    setLoading(true);
    movieService.searchMovies(heroSearch.trim(), 20).then((res) => {
      setSearchResults(res.data || []);
      setLoading(false);
    }).catch(() => {
      setSearchResults([]);
      setLoading(false);
    });
  };

  const displayedMovies = searchResults !== null
    ? searchResults
    : activeFilter === 'All'
      ? recommendations
      : recommendations.filter(m => (m.genres || []).includes(activeFilter));

  return (
    <div className="space-y-10 pb-16">

      {/* CINEMATIC HERO */}
      <div className="relative rounded-2xl overflow-hidden" style={{ background: 'linear-gradient(135deg, #1a1a1a 0%, #0d0d0d 60%, #1a1208 100%)' }}>
        <div className="absolute inset-0 opacity-[0.07]" style={{
          backgroundImage: 'radial-gradient(circle at 20% 50%, #D4A373 0%, transparent 60%)'
        }} />
        <div className="relative px-8 py-12 sm:px-14 sm:py-16 max-w-2xl">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="w-4 h-4 text-[#D4A373]" />
            <span className="text-xs font-semibold uppercase tracking-widest text-[#D4A373]">
              Discover Hidden Gems
            </span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-[#F5F5F5] tracking-tight leading-tight mb-3">
            Your Personal<br />
            <span className="text-[#D4A373]">Cinema</span> Universe
          </h1>
          <p className="text-sm text-[#A3A3A3] leading-relaxed max-w-lg mb-5">
            {catalogStats
              ? `Explore ${catalogStats.total_movies.toLocaleString()} films — curated by AI to uncover the movies you'll love but haven't found yet.`
              : 'Curated recommendations of hidden gems and acclaimed films tailored to your taste.'}
          </p>

          <form onSubmit={handleHeroSearch} className="flex flex-col sm:flex-row gap-3 max-w-md">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[#555]" />
              <input
                type="text"
                placeholder="Search any film by title..."
                value={heroSearch}
                onChange={(e) => setHeroSearch(e.target.value)}
                className="w-full bg-black/40 border border-[#333] rounded-lg pl-10 pr-3 py-2.5 text-sm text-[#F5F5F5] placeholder-[#555] focus:outline-none focus:border-[#D4A373]/40 backdrop-blur-sm"
              />
            </div>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-lg text-sm font-bold bg-[#D4A373] hover:bg-[#c49060] text-[#141414] transition-colors flex items-center justify-center gap-2 flex-shrink-0"
            >
              Search
              <ChevronRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      {/* RECOMMENDED FOR YOU */}
      <section className="space-y-5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-[#F5F5F5] tracking-tight flex items-center gap-2">
              {searchResults !== null ? (
                <>
                  <Search className="w-5 h-5 text-[#D4A373]" />
                  Search Results
                  <span className="text-sm font-normal text-[#737373] ml-1">({searchResults.length})</span>
                </>
              ) : (
                <>
                  <Film className="w-5 h-5 text-[#D4A373]" />
                  Recommended for You
                </>
              )}
            </h2>
            {searchResults === null && (
              <p className="text-xs text-[#737373] mt-0.5">
                A curated mix of hidden gems and acclaimed films based on your taste.
              </p>
            )}
          </div>

          <div className="flex items-center gap-2">
            {searchResults !== null && (
              <button onClick={loadFeed} className="text-xs text-[#D4A373] hover:text-[#c49060] font-semibold">
                ← Back
              </button>
            )}
            <button onClick={loadFeed} title="Refresh" className="p-1.5 rounded-md text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#222] transition-colors">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button onClick={onOpenOnboarding} title="Taste Profile" className="p-1.5 rounded-md text-[#A3A3A3] hover:text-[#D4A373] hover:bg-[#222] transition-colors">
              <Sliders className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Genre filter pills */}
        {searchResults === null && (
          <div className="flex flex-wrap gap-2">
            {GENRE_FILTERS.map((g) => (
              <button
                key={g}
                onClick={() => setActiveFilter(g)}
                className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                  activeFilter === g
                    ? 'bg-[#D4A373] text-[#141414] font-bold'
                    : 'bg-[#1C1C1C] border border-[#2B2B2B] text-[#A3A3A3] hover:text-[#F5F5F5] hover:border-[#444]'
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {[...Array(10)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-lg animate-pulse" />
            ))}
          </div>
        ) : displayedMovies.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {displayedMovies.map((m) => (
              <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />
            ))}
          </div>
        ) : (
          <div className="p-12 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B]">
            <Film className="w-10 h-10 text-[#333] mx-auto mb-3" />
            <p className="text-sm font-semibold text-[#F5F5F5]">
              {searchResults !== null ? 'No movies found.' : 'No movies matching this filter.'}
            </p>
            <p className="text-xs text-[#737373] mt-1">Try adjusting your search or taste profile.</p>
          </div>
        )}
      </section>

      {/* TASTE INFO BAR */}
      {activeGenres.length > 0 && searchResults === null && (
        <div className="rounded-lg bg-[#1C1C1C] border border-[#2B2B2B] px-4 py-3 flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-[#D4A373]" />
            <span className="text-xs font-semibold text-[#737373]">Tuned for:</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {activeGenres.map((g) => (
              <span key={g} className="px-2 py-0.5 rounded bg-[#D4A373]/10 border border-[#D4A373]/20 text-[#D4A373] text-[11px] font-medium">
                {g}
              </span>
            ))}
          </div>
          <button onClick={onOpenOnboarding} className="ml-auto text-xs text-[#737373] hover:text-[#D4A373] font-medium">
            Edit →
          </button>
        </div>
      )}
    </div>
  );
}
