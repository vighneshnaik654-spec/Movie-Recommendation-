import React, { useState } from 'react';
import Navbar from './components/Navbar';
import DiscoverPage from './pages/DiscoverPage';
import LibraryPage from './pages/LibraryPage';
import MovieDetailsModal from './components/MovieDetailsModal';
import OnboardingModal from './components/OnboardingModal';
import AuthModal from './components/AuthModal';
import { movieService } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('home');
  const [selectedMovie, setSelectedMovie] = useState(null);
  const [isOnboardingOpen, setIsOnboardingOpen] = useState(false);
  const [isAuthOpen, setIsAuthOpen] = useState(false);

  const handleSelectMovie = async (movie) => {
    try {
      const res = await movieService.getMovieDetails(movie.movieId);
      setSelectedMovie(res.data);
    } catch {
      setSelectedMovie(movie);
    }
  };

  return (
    <div className="min-h-screen bg-[#141414] text-[#F5F5F5] flex flex-col font-sans selection:bg-[#D4A373] selection:text-[#141414]">
      {/* Top Navigation */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onOpenAuth={() => setIsAuthOpen(true)}
        onOpenOnboarding={() => setIsOnboardingOpen(true)}
        onSelectMovie={handleSelectMovie}
      />

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 pt-6">
        {(activeTab === 'home' || activeTab === 'discover' || activeTab === 'genres') && (
          <DiscoverPage
            onSelectMovie={handleSelectMovie}
            onOpenOnboarding={() => setIsOnboardingOpen(true)}
          />
        )}

        {(activeTab === 'favourites' || activeTab === 'watched' || activeTab === 'profile') && (
          <LibraryPage
            defaultTab={activeTab === 'watched' ? 'watched' : 'favourites'}
            onSelectMovie={handleSelectMovie}
            onOpenOnboarding={() => setIsOnboardingOpen(true)}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-[#222222] bg-[#141414] py-8 text-center text-xs text-[#737373]">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="font-medium text-[#A3A3A3]">
            CineTail • Movie Recommendation Platform
          </p>
          <p className="text-[11px] text-[#666666]">
            Powered by MovieLens Dataset • Balanced Long-Tail & Highly Rated Discovery
          </p>
        </div>
      </footer>

      {/* Movie Details Modal */}
      <MovieDetailsModal
        movie={selectedMovie}
        onClose={() => setSelectedMovie(null)}
        onSelectRelated={handleSelectMovie}
      />

      {/* Taste Preferences Modal */}
      <OnboardingModal
        isOpen={isOnboardingOpen}
        onClose={() => setIsOnboardingOpen(false)}
      />

      {/* Sign In Modal */}
      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
      />
    </div>
  );
}
