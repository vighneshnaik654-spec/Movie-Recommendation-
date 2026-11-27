import React, { useState, useEffect, useRef } from 'react';
import { Search, Heart, Eye, User, LogOut, X, Compass, Film, Sliders } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { movieService } from '../services/api';

export default function Navbar({ activeTab, setActiveTab, onOpenAuth, onOpenOnboarding, onSelectMovie }) {
  const { user, logout, favourites, watched } = useAuth();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [showSearchDropdown, setShowSearchDropdown] = useState(false);
  const searchRef = useRef(null);

  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      setShowSearchDropdown(false);
      return;
    }

    const timer = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await movieService.searchMovies(searchQuery.trim());
        setSearchResults(res.data);
        setShowSearchDropdown(true);
      } catch (err) {
        console.error('Search error:', err);
      } finally {
        setSearching(false);
      }
    }, 280);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setShowSearchDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <nav className="sticky top-0 z-40 bg-[#141414]/95 backdrop-blur-md border-b border-[#292929] px-4 lg:px-8 py-3 transition-colors">
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-4">
        {/* Brand Logo & Name */}
        <div 
          onClick={() => setActiveTab('home')} 
          className="flex items-center gap-2.5 cursor-pointer group flex-shrink-0"
        >
          <div className="w-8 h-8 rounded-lg bg-[#222222] border border-[#353535] flex items-center justify-center text-[#D4A373] group-hover:border-[#D4A373]/50 transition-colors">
            <Film className="w-4 h-4" />
          </div>
          <span className="font-bold text-lg text-[#F5F5F5] tracking-tight font-sans">
            Cine<span className="text-[#D4A373]">Tail</span>
          </span>
        </div>

        {/* Navigation Links: Home, Discover, Genres, Favourites, Watched */}
        <div className="hidden md:flex items-center gap-1 text-sm font-medium">
          <button
            onClick={() => setActiveTab('home')}
            className={`px-3 py-1.5 rounded-md transition-colors ${
              activeTab === 'home' 
                ? 'text-[#F5F5F5] bg-[#222222]' 
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1C1C1C]'
            }`}
          >
            Home
          </button>

          <button
            onClick={() => setActiveTab('discover')}
            className={`px-3 py-1.5 rounded-md transition-colors ${
              activeTab === 'discover' 
                ? 'text-[#F5F5F5] bg-[#222222]' 
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1C1C1C]'
            }`}
          >
            Discover
          </button>

          <button
            onClick={() => setActiveTab('genres')}
            className={`px-3 py-1.5 rounded-md transition-colors ${
              activeTab === 'genres' || activeTab === 'genre-detail'
                ? 'text-[#F5F5F5] bg-[#222222]' 
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1C1C1C]'
            }`}
          >
            Genres
          </button>

          <button
            onClick={() => setActiveTab('favourites')}
            className={`px-3 py-1.5 rounded-md transition-colors flex items-center gap-1.5 ${
              activeTab === 'favourites' 
                ? 'text-[#F5F5F5] bg-[#222222]' 
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1C1C1C]'
            }`}
          >
            <Heart className="w-3.5 h-3.5 text-rose-500" />
            Favourites
            {favourites.size > 0 && (
              <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-[#292929] text-[#A3A3A3]">
                {favourites.size}
              </span>
            )}
          </button>

          <button
            onClick={() => setActiveTab('watched')}
            className={`px-3 py-1.5 rounded-md transition-colors flex items-center gap-1.5 ${
              activeTab === 'watched' 
                ? 'text-[#F5F5F5] bg-[#222222]' 
                : 'text-[#A3A3A3] hover:text-[#F5F5F5] hover:bg-[#1C1C1C]'
            }`}
          >
            <Eye className="w-3.5 h-3.5 text-sky-400" />
            Watched
            {watched.size > 0 && (
              <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-[#292929] text-[#A3A3A3]">
                {watched.size}
              </span>
            )}
          </button>
        </div>

        {/* Search Bar */}
        <div ref={searchRef} className="relative flex-1 max-w-xs sm:max-w-sm">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#737373]" />
            <input
              type="text"
              placeholder="Search movies..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => searchQuery && setShowSearchDropdown(true)}
              className="w-full bg-[#1C1C1C] border border-[#2E2E2E] rounded-md pl-9 pr-8 py-1.5 text-xs text-[#F5F5F5] placeholder-[#737373] focus:outline-none focus:border-[#4A4A4A] transition-colors"
            />
            {searchQuery && (
              <button 
                onClick={() => setSearchQuery('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#737373] hover:text-white"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Search Dropdown */}
          {showSearchDropdown && (
            <div className="absolute top-full mt-1.5 w-full bg-[#1C1C1C] border border-[#353535] rounded-lg shadow-xl overflow-hidden z-50 max-h-80 overflow-y-auto">
              {searching ? (
                <div className="p-3 text-center text-xs text-[#A3A3A3]">Searching...</div>
              ) : searchResults.length > 0 ? (
                <div className="divide-y divide-[#262626]">
                  {searchResults.map((m) => (
                    <div
                      key={m.movieId}
                      onClick={() => {
                        onSelectMovie(m);
                        setShowSearchDropdown(false);
                        setSearchQuery('');
                      }}
                      className="p-2.5 flex items-center gap-3 hover:bg-[#262626] cursor-pointer transition-colors"
                    >
                      <img 
                        src={m.poster_url} 
                        alt={m.clean_title} 
                        className="w-8 h-12 object-cover rounded bg-[#141414] flex-shrink-0"
                      />
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-semibold text-[#F5F5F5] truncate">{m.clean_title}</p>
                        <p className="text-[11px] text-[#A3A3A3] mt-0.5">
                          {m.year} • ★ {(((m.bayesian_rating || m.avg_rating || 0) * 2)).toFixed(1)}/10
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-3 text-center text-xs text-[#A3A3A3]">No results found</div>
              )}
            </div>
          )}
        </div>

        {/* Right Actions: Taste Settings & Profile */}
        <div className="flex items-center gap-2">
          <button
            onClick={onOpenOnboarding}
            title="Preferences"
            className="p-2 rounded-md bg-[#1C1C1C] border border-[#2E2E2E] text-[#A3A3A3] hover:text-[#F5F5F5] transition-colors"
          >
            <Sliders className="w-4 h-4" />
          </button>

          {user ? (
            <div className="flex items-center gap-2">
              <button
                onClick={() => setActiveTab('profile')}
                className="text-xs font-medium text-[#F5F5F5] hover:text-[#D4A373] transition-colors hidden sm:inline"
              >
                {user.username}
              </button>
              <button
                onClick={logout}
                title="Sign Out"
                className="p-2 text-[#A3A3A3] hover:text-red-400 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="px-3.5 py-1.5 rounded-md text-xs font-semibold bg-[#292929] hover:bg-[#333333] border border-[#3A3A3A] text-[#F5F5F5] transition-colors"
            >
              Sign In
            </button>
          )}
        </div>
      </div>
    </nav>
  );
}
