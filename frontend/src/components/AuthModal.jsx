import React, { useState } from 'react';
import { X, User, Mail, Lock } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function AuthModal({ isOpen, onClose }) {
  const { login, register } = useAuth();
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      if (isRegister) {
        await register(username, email, password, ['Sci-Fi', 'Drama', 'Thriller'], []);
      } else {
        await login(username || email, password);
      }
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div 
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-sm bg-[#1C1C1C] border border-[#353535] rounded-xl p-6 space-y-5 relative shadow-2xl"
      >
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1.5 rounded text-[#737373] hover:text-[#F5F5F5]"
        >
          <X className="w-4 h-4" />
        </button>

        <div>
          <h2 className="text-xl font-bold text-[#F5F5F5]">
            {isRegister ? 'Create Account' : 'Sign In'}
          </h2>
          <p className="text-xs text-[#888888] mt-1">
            {isRegister 
              ? 'Save favourites, track watch history, and sync ratings.' 
              : 'Sign in to access your saved movies and preferences.'}
          </p>
        </div>

        {error && (
          <div className="p-2.5 rounded bg-red-900/30 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="text-xs font-medium text-[#A3A3A3] block mb-1">Username</label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-[#141414] border border-[#333333] rounded-md px-3 py-2 text-xs text-[#F5F5F5] focus:outline-none focus:border-[#555555]"
            />
          </div>

          {isRegister && (
            <div>
              <label className="text-xs font-medium text-[#A3A3A3] block mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#141414] border border-[#333333] rounded-md px-3 py-2 text-xs text-[#F5F5F5] focus:outline-none focus:border-[#555555]"
              />
            </div>
          )}

          <div>
            <label className="text-xs font-medium text-[#A3A3A3] block mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-[#141414] border border-[#333333] rounded-md px-3 py-2 text-xs text-[#F5F5F5] focus:outline-none focus:border-[#555555]"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2 rounded-md text-xs font-bold bg-[#D4A373] hover:bg-[#E5A93C] text-[#141414] transition-colors mt-2 disabled:opacity-50"
          >
            {loading ? 'Please wait...' : (isRegister ? 'Register' : 'Sign In')}
          </button>
        </form>

        <div className="pt-2 text-center text-xs text-[#888888]">
          {isRegister ? (
            <span>
              Already registered?{' '}
              <button onClick={() => setIsRegister(false)} className="text-[#D4A373] hover:underline">
                Sign In
              </button>
            </span>
          ) : (
            <span>
              No account yet?{' '}
              <button onClick={() => setIsRegister(true)} className="text-[#D4A373] hover:underline">
                Register
              </button>
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
