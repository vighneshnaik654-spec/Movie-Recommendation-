import React, { useState } from 'react';
import { Sliders, Check } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function OnboardingModal({ isOpen, onClose }) {
  const { activeGenres, updatePreferences } = useAuth();
  const [selectedGenres, setSelectedGenres] = useState(activeGenres || ['Sci-Fi', 'Thriller', 'Drama']);

  if (!isOpen) return null;

  const ALL_GENRES = [
    'Action', 'Adventure', 'Animation', 'Comedy', 'Crime',
    'Documentary', 'Drama', 'Fantasy', 'Film-Noir', 'Horror',
    'Musical', 'Mystery', 'Romance', 'Sci-Fi', 'Thriller', 'War', 'Western'
  ];

  const toggleGenre = (g) => {
    if (selectedGenres.includes(g)) {
      if (selectedGenres.length > 1) {
        setSelectedGenres(selectedGenres.filter((item) => item !== g));
      }
    } else {
      setSelectedGenres([...selectedGenres, g]);
    }
  };

  const handleSave = async () => {
    await updatePreferences(selectedGenres, []);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div 
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-xl bg-[#1C1C1C] border border-[#353535] rounded-xl p-6 sm:p-8 space-y-6 shadow-2xl"
      >
        <div className="space-y-1.5">
          <h2 className="text-xl font-bold text-[#F5F5F5]">
            Customize Your Movie Preferences
          </h2>
          <p className="text-xs text-[#A3A3A3]">
            Select your preferred genres. Recommendations will balance lesser-known long-tail discoveries and highly rated titles across these categories.
          </p>
        </div>

        {/* Genre Selection */}
        <div className="space-y-2">
          <div className="flex flex-wrap gap-2">
            {ALL_GENRES.map((g) => {
              const active = selectedGenres.includes(g);
              return (
                <button
                  key={g}
                  type="button"
                  onClick={() => toggleGenre(g)}
                  className={`px-3.5 py-1.5 rounded-md text-xs font-medium transition-colors flex items-center gap-1.5 border ${
                    active 
                      ? 'bg-[#D4A373] text-[#141414] font-bold border-[#D4A373]' 
                      : 'bg-[#141414] border-[#2E2E2E] text-[#A3A3A3] hover:text-[#F5F5F5]'
                  }`}
                >
                  {g}
                  {active && <Check className="w-3.5 h-3.5 stroke-[2.5]" />}
                </button>
              );
            })}
          </div>
        </div>

        {/* Action Button */}
        <div className="pt-4 border-t border-[#292929] flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs text-[#A3A3A3] hover:text-[#F5F5F5]"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="px-5 py-2 rounded-md text-xs font-bold bg-[#D4A373] hover:bg-[#E5A93C] text-[#141414] transition-colors"
          >
            Save Preferences
          </button>
        </div>
      </div>
    </div>
  );
}
