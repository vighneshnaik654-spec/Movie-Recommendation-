import React, { useState } from 'react';
import { X, Star, Heart, Eye, Film } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function MovieDetailsModal({ movie, onClose, onSelectRelated }) {
  const { favourites, watched, ratings, toggleFavourite, toggleWatched, setMovieRating } = useAuth();
  const [hoverRating, setHoverRating] = useState(0);

  if (!movie) return null;

  const isFav = favourites.has(movie.movieId);
  const isWatched = watched.has(movie.movieId);
  const userRating10 = Math.round((ratings[movie.movieId] || 0) * 2);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div 
        onClick={(e) => e.stopPropagation()}
        className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-[#1C1C1C] border border-[#353535] rounded-xl shadow-2xl overflow-hidden flex flex-col"
      >
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute top-3.5 right-3.5 z-20 p-2 rounded-lg bg-black/60 text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-black/90 transition-colors"
        >
          <X className="w-4 h-4" />
        </button>

        {/* Header / Backdrop Section */}
        <div className="relative p-6 sm:p-8 bg-[#222222] border-b border-[#2E2E2E] flex flex-col sm:flex-row gap-6 items-start">
          <img
            src={movie.poster_url}
            alt={movie.clean_title}
            className="w-32 sm:w-44 aspect-[2/3] object-cover rounded-lg shadow-lg border border-[#353535] bg-[#141414] flex-shrink-0"
          />

          <div className="min-w-0 flex-1 space-y-3">
            <div>
              <h2 className="text-xl sm:text-2xl font-bold text-[#F5F5F5] tracking-tight">
                {movie.clean_title}
              </h2>
              <p className="text-xs text-[#A3A3A3] mt-1">
                {movie.year ? `${movie.year} • ` : ''}{(movie.genres || []).join(' • ')}
              </p>
            </div>

            {/* Rating Details */}
            <div className="flex flex-wrap items-center gap-4 text-xs pt-1">
              <div className="flex items-center gap-1.5 bg-[#1C1C1C] px-3 py-1.5 rounded-md border border-[#333333]">
                <Star className="w-4 h-4 text-[#D4A373] fill-[#D4A373]" />
                <span className="font-bold text-[#F5F5F5] text-sm">
                  {((movie.bayesian_rating || movie.avg_rating || 0) * 2).toFixed(1)}
                </span>
                <span className="text-[#737373]">/10</span>
              </div>

              <div className="text-[#888888]">
                <span>{movie.rating_count ? `${movie.rating_count.toLocaleString()} ratings` : ''}</span>
                <span className="mx-2">•</span>
                <span>{Math.round(movie.popularity_score || 0)}% popularity</span>
              </div>
            </div>

            {/* Quick Actions & 5-Star Rating */}
            <div className="pt-2 flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => toggleFavourite(movie.movieId)}
                  className={`px-3.5 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition-colors border ${
                    isFav 
                      ? 'bg-rose-600 border-rose-500 text-white' 
                      : 'bg-[#292929] border-[#3A3A3A] text-[#A3A3A3] hover:text-[#F5F5F5]'
                  }`}
                >
                  <Heart className={`w-3.5 h-3.5 ${isFav ? 'fill-current' : ''}`} />
                  {isFav ? 'Favourited' : 'Add to Favourites'}
                </button>

                <button
                  onClick={() => toggleWatched(movie.movieId)}
                  className={`px-3.5 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition-colors border ${
                    isWatched 
                      ? 'bg-sky-600 border-sky-500 text-white' 
                      : 'bg-[#292929] border-[#3A3A3A] text-[#A3A3A3] hover:text-[#F5F5F5]'
                  }`}
                >
                  <Eye className={`w-3.5 h-3.5 ${isWatched ? 'fill-current' : ''}`} />
                  {isWatched ? 'Watched' : 'Mark as Watched'}
                </button>
              </div>

              {/* User Rating Widget (Scale of 10) */}
              <div className="flex items-center gap-0.5 pl-2 border-l border-[#353535]">
                <span className="text-[11px] text-[#888888] mr-1.5">Rate:</span>
                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((score) => (
                  <button
                    key={score}
                    title={`${score}/10`}
                    onMouseEnter={() => setHoverRating(score)}
                    onMouseLeave={() => setHoverRating(0)}
                    onClick={() => setMovieRating(movie.movieId, score / 2)}
                    className="p-0.5 hover:scale-110 transition-transform"
                  >
                    <Star
                      className={`w-3.5 h-3.5 ${
                        (hoverRating || userRating10) >= score 
                          ? 'text-[#D4A373] fill-[#D4A373]' 
                          : 'text-[#444444]'
                      }`}
                    />
                  </button>
                ))}
                {(hoverRating || userRating10) > 0 && (
                  <span className="text-[11px] font-semibold text-[#D4A373] ml-1.5">
                    {hoverRating || userRating10}/10
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Content Body */}
        <div className="p-6 sm:p-8 space-y-6">
          {/* Overview */}
          <div>
            <h4 className="text-xs font-semibold text-[#888888] uppercase tracking-wider mb-2">Synopsis</h4>
            <p className="text-sm text-[#D4D4D4] leading-relaxed">
              {movie.overview}
            </p>
          </div>

          {/* Related Recommendations */}
          {movie.similar_hidden_gems && movie.similar_hidden_gems.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-[#888888] uppercase tracking-wider mb-3 flex items-center gap-1.5">
                <Film className="w-3.5 h-3.5 text-[#D4A373]" />
                Similar Recommendations
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
                {movie.similar_hidden_gems.map((sim) => (
                  <div
                    key={sim.movieId}
                    onClick={() => onSelectRelated(sim)}
                    className="group bg-[#222222] border border-[#2E2E2E] hover:border-[#444444] rounded-md overflow-hidden cursor-pointer transition-all"
                  >
                    <div className="aspect-[2/3] w-full bg-[#141414]">
                      <img
                        src={sim.poster_url}
                        alt={sim.clean_title}
                        className="w-full h-full object-cover group-hover:scale-102 transition-transform"
                      />
                    </div>
                    <div className="p-2">
                      <p className="text-[11px] font-semibold text-[#F5F5F5] truncate group-hover:text-[#D4A373] transition-colors">
                        {sim.clean_title}
                      </p>
                      <p className="text-[10px] text-[#737373] mt-0.5">
                        ★ {(((sim.bayesian_rating || sim.avg_rating || 0) * 2)).toFixed(1)}/10
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
