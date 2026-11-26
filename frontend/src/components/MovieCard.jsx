import React, { useState } from 'react';
import { Star, Heart, Eye } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function MovieCard({ movie, onSelect }) {
  const { favourites, watched, toggleFavourite, toggleWatched } = useAuth();
  const [imgError, setImgError] = useState(false);

  const isFav = favourites.has(movie.movieId);
  const isWatched = watched.has(movie.movieId);

  // Audience rating (Bayesian or average)
  const rating = (movie.bayesian_rating || movie.avg_rating || 0).toFixed(1);
  const popularity = Math.round(movie.popularity_score || 0);
  const genreLabel = (movie.genres || []).slice(0, 2).join(' • ');

  return (
    <div
      onClick={() => onSelect(movie)}
      className="group relative bg-[#1C1C1C] border border-[#2B2B2B] hover:border-[#444444] rounded-lg overflow-hidden transition-all duration-200 cursor-pointer flex flex-col h-full shadow-sm hover:shadow-md"
    >
      {/* Movie Poster Image (Portrait 2:3 ratio) */}
      <div className="relative aspect-[2/3] w-full bg-[#141414] overflow-hidden">
        <img
          src={imgError ? movie.poster_fallback || '' : movie.poster_url}
          alt={movie.clean_title}
          loading="lazy"
          onError={() => setImgError(true)}
          className="w-full h-full object-cover group-hover:scale-102 transition-transform duration-300"
        />

        {/* Subtle Dark Gradient at Bottom of Poster */}
        <div className="absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-[#1C1C1C] via-[#1C1C1C]/40 to-transparent" />

        {/* Quick Action Buttons (Top Right) */}
        <div className="absolute top-2 right-2 flex items-center gap-1.5 z-10 opacity-90 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleFavourite(movie.movieId);
            }}
            title={isFav ? "Remove from Favourites" : "Add to Favourites"}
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
            title={isWatched ? "Marked as Watched" : "Mark as Watched"}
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
      <div className="p-3 flex flex-col flex-1 justify-between gap-1.5 bg-[#1C1C1C]">
        <div>
          <h3 className="text-xs sm:text-sm font-semibold text-[#F5F5F5] group-hover:text-[#D4A373] transition-colors line-clamp-1 leading-snug">
            {movie.clean_title}
          </h3>
          <p className="text-[11px] text-[#888888] mt-0.5 truncate">
            {movie.year ? `${movie.year} • ` : ''}{genreLabel}
          </p>
        </div>

        {/* Rating & Popularity Row */}
        <div className="pt-2 border-t border-[#262626] flex items-center justify-between text-xs">
          {/* Average Audience Rating */}
          <div className="flex items-center gap-1">
            <Star className="w-3.5 h-3.5 text-[#D4A373] fill-[#D4A373]" />
            <span className="font-semibold text-[#F5F5F5]">{rating}</span>
            <span className="text-[10px] text-[#666666]">/5</span>
          </div>

          {/* Popularity metric (Subtle & Secondary) */}
          <span className="text-[11px] text-[#737373]">
            {popularity}% popularity
          </span>
        </div>
      </div>
    </div>
  );
}
