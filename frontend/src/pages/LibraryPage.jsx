import React, { useState, useEffect } from 'react';
import { Heart, Eye, Star, Sliders, Film } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { movieService } from '../services/api';
import MovieCard from '../components/MovieCard';

export default function LibraryPage({ defaultTab = 'favourites', onSelectMovie, onOpenOnboarding }) {
  const { user, favourites, watched, ratings, activeGenres } = useAuth();
  const [activeSubTab, setActiveSubTab] = useState(defaultTab);
  const [favouriteMovies, setFavouriteMovies] = useState([]);
  const [watchedMovies, setWatchedMovies] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setActiveSubTab(defaultTab);
  }, [defaultTab]);

  useEffect(() => {
    loadLibraryDetails();
  }, [favourites, watched]);

  const loadLibraryDetails = async () => {
    setLoading(true);
    try {
      const favIds = Array.from(favourites).slice(0, 24);
      const watchedIds = Array.from(watched).slice(0, 24);

      const [favData, watchData] = await Promise.all([
        Promise.all(favIds.map((id) => movieService.getMovieDetails(id).then((r) => r.data).catch(() => null))),
        Promise.all(watchedIds.map((id) => movieService.getMovieDetails(id).then((r) => r.data).catch(() => null)))
      ]);

      setFavouriteMovies(favData.filter(Boolean));
      setWatchedMovies(watchData.filter(Boolean));
    } catch (err) {
      console.error('Error loading library details:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 pb-16 animate-fade-in">
      {/* Header Profile / Taste Summary */}
      <div className="p-6 sm:p-8 rounded-xl bg-[#1C1C1C] border border-[#2B2B2B] flex flex-wrap items-center justify-between gap-6">
        <div className="space-y-1.5">
          <span className="text-xs font-semibold uppercase tracking-widest text-[#D4A373] block">
            Personal Registry
          </span>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#F5F5F5] tracking-tight">
            {user ? `${user.username}'s Library` : 'Your Movie Library'}
          </h1>
          <p className="text-xs text-[#A3A3A3]">
            Your saved films directly personalize your recommendations.
          </p>

          <div className="flex flex-wrap items-center gap-1.5 pt-2">
            <span className="text-xs text-[#888888] font-medium mr-1">Tuned for:</span>
            {activeGenres.map((g) => (
              <span key={g} className="px-2 py-0.5 rounded bg-[#262626] border border-[#333333] text-[#F5F5F5] text-[11px]">
                {g}
              </span>
            ))}
          </div>
        </div>

        {/* Stats */}
        <div className="flex items-center gap-3">
          <div className="p-3.5 rounded-lg bg-[#141414] border border-[#2B2B2B] text-center min-w-[80px]">
            <p className="text-lg font-bold text-[#F5F5F5]">{favourites.size}</p>
            <span className="text-[10px] text-[#888888] uppercase tracking-wider">Favourites</span>
          </div>

          <div className="p-3.5 rounded-lg bg-[#141414] border border-[#2B2B2B] text-center min-w-[80px]">
            <p className="text-lg font-bold text-[#F5F5F5]">{watched.size}</p>
            <span className="text-[10px] text-[#888888] uppercase tracking-wider">Watched</span>
          </div>

          <div className="p-3.5 rounded-lg bg-[#141414] border border-[#2B2B2B] text-center min-w-[80px]">
            <p className="text-lg font-bold text-[#D4A373]">{Object.keys(ratings).length}</p>
            <span className="text-[10px] text-[#888888] uppercase tracking-wider">Rated</span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center justify-between border-b border-[#292929] pb-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setActiveSubTab('favourites')}
            className={`px-4 py-2 rounded-md text-xs font-semibold flex items-center gap-2 transition-colors ${
              activeSubTab === 'favourites'
                ? 'bg-[#292929] text-[#F5F5F5] border border-[#3A3A3A]'
                : 'text-[#A3A3A3] hover:text-[#F5F5F5]'
            }`}
          >
            <Heart className="w-3.5 h-3.5 text-rose-500" />
            Favourites ({favourites.size})
          </button>

          <button
            onClick={() => setActiveSubTab('watched')}
            className={`px-4 py-2 rounded-md text-xs font-semibold flex items-center gap-2 transition-colors ${
              activeSubTab === 'watched'
                ? 'bg-[#292929] text-[#F5F5F5] border border-[#3A3A3A]'
                : 'text-[#A3A3A3] hover:text-[#F5F5F5]'
            }`}
          >
            <Eye className="w-3.5 h-3.5 text-sky-400" />
            Watched ({watched.size})
          </button>
        </div>

        <button
          onClick={onOpenOnboarding}
          className="text-xs text-[#D4A373] hover:text-[#E5A93C] font-semibold flex items-center gap-1.5 transition-colors"
        >
          <Sliders className="w-3.5 h-3.5" />
          Edit Preferences
        </button>
      </div>

      {/* Movie Grid */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="aspect-[2/3] bg-[#1C1C1C] rounded-lg animate-pulse" />
          ))}
        </div>
      ) : activeSubTab === 'favourites' ? (
        favouriteMovies.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4">
            {favouriteMovies.map((m) => (
              <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />
            ))}
          </div>
        ) : (
          <div className="p-12 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B] space-y-2">
            <Heart className="w-8 h-8 text-[#555555] mx-auto" />
            <h3 className="text-sm font-semibold text-[#F5F5F5]">No favourite movies saved</h3>
            <p className="text-xs text-[#737373] max-w-sm mx-auto">
              Click the heart icon on any discovered movie card to add it to your favourites.
            </p>
          </div>
        )
      ) : watchedMovies.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4">
          {watchedMovies.map((m) => (
            <MovieCard key={m.movieId} movie={m} onSelect={onSelectMovie} />
          ))}
        </div>
      ) : (
        <div className="p-12 text-center rounded-xl bg-[#1C1C1C] border border-[#2B2B2B] space-y-2">
          <Eye className="w-8 h-8 text-[#555555] mx-auto" />
          <h3 className="text-sm font-semibold text-[#F5F5F5]">No watched movies recorded</h3>
          <p className="text-xs text-[#737373] max-w-sm mx-auto">
            Mark movies as watched to filter them out of future recommendation feeds.
          </p>
        </div>
      )}
    </div>
  );
}
