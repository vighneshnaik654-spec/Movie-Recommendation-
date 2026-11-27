import React, { useState, useEffect } from 'react';
import { Star, Heart, Eye } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function MovieCard({ movie, onSelect }) {
  const { favourites, watched, toggleFavourite, toggleWatched } = useAuth();
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setImgError(false);
  }, [movie.movieId, movie.poster_url]);

  const isFav = favourites.has(movie.movieId);
  const isWatched = watched.has(movie.movieId);

  const rating = ((movie.bayesian_rating || movie.avg_rating || 0) * 2).toFixed(1);
  const popularity = Math.round(movie.popularity_score || 0);
  const genreLabel = (movie.genres || []).slice(0, 2).join(' • ');
  const showFallback = imgError || !movie.poster_url;

  return (
    <div
      onClick={() => onSelect(movie)}
      className="group relative bg-[#202020] border border-[#333333] hover:border-[#4A4A4A] rounded-lg overflow-hidden transition-all duration-200 cursor-pointer flex flex-col h-full shadow-sm hover:shadow-md"
    >
      {/* Movie Poster Image (Portrait 2:3 ratio) */}
      <div className="relative aspect-[2/3] w-full bg-[#141414] overflow-hidden">
        {!showFallback ? (
          <img
            src={movie.poster_url}
            alt={movie.clean_title}
            loading="lazy"
            onError={() => setImgError(true)}
            className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center p-4 text-center bg-gradient-to-b from-[#202020] to-[#141414]">
            <p className="text-sm font-semibold text-[#E5E5E5] line-clamp-3 leading-snug">
              {movie.clean_title}
            </p>
            {movie.year && (
              <span className="text-xs text-[#888888] mt-1.5">{movie.year}</span>
            )}
          </div>
        )}

        {/* Subtle Dark Gradient at Bottom of Poster */}
        <div className="absolute inset-x-0 bottom-0 h-14 bg-gradient-to-t from-[#202020] via-[#202020]/30 to-transparent pointer-events-none" />

        {/* Quick Action Buttons (Top Right) */}
        <div className="absolute top-2 right-2 flex items-center gap-1.5 z-10 opacity-90 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleFavourite(movie.movieId);
            }}
            title={isFav ? 'Remove from Favourites' : 'Add to Favourites'}
            className={`p-1.5 rounded-md backdrop-blur-md transition-colors ${
              isFav
                ? 'bg-rose-600/90 text-white'
                : 'bg-black/60 text-[#A3A3A3] hover:text-white hover:bg-black/80'
            }`}
          >
            <Heart className={`w-3.5 h-3.5 ${isFav ? 'fill-current' : ''}`} />
          </button>

          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleWatched(movie.movieId);
            }}
            title={isWatched ? 'Marked as Watched' : 'Mark as Watched'}
            className={`p-1.5 rounded-md backdrop-blur-md transition-colors ${
              isWatched
                ? 'bg-sky-600/90 text-white'
                : 'bg-black/60 text-[#A3A3A3] hover:text-white hover:bg-black/80'
            }`}
          >
            <Eye className={`w-3.5 h-3.5 ${isWatched ? 'fill-current' : ''}`} />
          </button>
        </div>
      </div>

      {/* Movie Details (Clean & Minimalist) */}
      <div className="p-3 flex flex-col flex-1 justify-between gap-2 bg-[#202020]">
        <div className="min-w-0">
          <h3
            title={movie.clean_title}
            className="text-xs sm:text-sm font-semibold text-[#F5F5F5] group-hover:text-[#D4A373] transition-colors line-clamp-2 min-h-[2.25rem] leading-snug"
          >
            {movie.clean_title}
          </h3>
          <p
            title={`${movie.year ? `${movie.year} • ` : ''}${genreLabel}`}
            className="text-[11px] text-[#A3A3A3] mt-1 truncate"
          >
            {movie.year ? `${movie.year}` : ''}
            {movie.year && genreLabel ? ' • ' : ''}
            {genreLabel}
          </p>
        </div>

        {/* Rating & Popularity Row */}
        <div className="pt-2 border-t border-[#2E2E2E] flex items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-1 flex-shrink-0">
            <Star className="w-3.5 h-3.5 text-[#D4A373] fill-[#D4A373]" />
            <span className="font-semibold text-[#F5F5F5]">{rating}</span>
            <span className="text-[10px] text-[#737373]">/10</span>
          </div>

          <span className="text-[11px] text-[#A3A3A3] truncate">
            {popularity}% popularity
          </span>
        </div>
      </div>
    </div>
  );
}
