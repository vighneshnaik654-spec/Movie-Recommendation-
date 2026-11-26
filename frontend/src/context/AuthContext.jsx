import React, { createContext, useContext, useState, useEffect } from 'react';
import { userService } from '../services/api';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('cinetail_token'));
  const [loading, setLoading] = useState(true);

  // User state collections
  const [favourites, setFavourites] = useState(new Set());
  const [watched, setWatched] = useState(new Set());
  const [ratings, setRatings] = useState({}); // { movieId: rating }

  // Guest preferences
  const [guestGenres, setGuestGenres] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('cinetail_guest_genres')) || ['Sci-Fi', 'Drama', 'Thriller'];
    } catch {
      return ['Sci-Fi', 'Drama', 'Thriller'];
    }
  });
  const [guestMoods, setGuestMoods] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('cinetail_guest_moods')) || ['thriller', 'mind-bending'];
    } catch {
      return ['thriller', 'mind-bending'];
    }
  });

  // Load user data on startup
  useEffect(() => {
    const initAuth = async () => {
      if (token) {
        try {
          const profileRes = await userService.getProfile();
          setUser(profileRes.data);

          // Fetch user collections
          const [favRes, watchedRes, ratingsRes] = await Promise.all([
            userService.getFavourites(),
            userService.getWatched(),
            userService.getRatings(),
          ]);

          setFavourites(new Set(favRes.data.map((f) => f.movieId)));
          setWatched(new Set(watchedRes.data.map((w) => w.movieId)));
          const ratingsMap = {};
          ratingsRes.data.forEach((r) => {
            ratingsMap[r.movieId] = r.rating;
          });
          setRatings(ratingsMap);
        } catch (err) {
          console.warn('Session expired, logging out:', err);
          logout();
        }
      }
      setLoading(false);
    };

    initAuth();
  }, [token]);

  const login = async (username_or_email, password) => {
    const res = await userService.login({ username_or_email, password });
    localStorage.setItem('cinetail_token', res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data;
  };

  const register = async (username, email, password, genres, moods) => {
    const res = await userService.register({ username, email, password, genres, moods });
    localStorage.setItem('cinetail_token', res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data;
  };

  const logout = () => {
    localStorage.removeItem('cinetail_token');
    setToken(null);
    setUser(null);
    setFavourites(new Set());
    setWatched(new Set());
    setRatings({});
  };

  const toggleFavourite = async (movieId) => {
    const isFav = favourites.has(movieId);
    const newFavs = new Set(favourites);
    if (isFav) {
      newFavs.delete(movieId);
      setFavourites(newFavs);
      if (user) await userService.removeFavourite(movieId);
    } else {
      newFavs.add(movieId);
      setFavourites(newFavs);
      if (user) await userService.addFavourite(movieId);
    }
  };

  const toggleWatched = async (movieId) => {
    const isWatched = watched.has(movieId);
    const newWatched = new Set(watched);
    if (isWatched) {
      newWatched.delete(movieId);
      setWatched(newWatched);
      if (user) await userService.unmarkWatched(movieId);
    } else {
      newWatched.add(movieId);
      setWatched(newWatched);
      if (user) await userService.markWatched(movieId);
    }
  };

  const setMovieRating = async (movieId, score) => {
    setRatings((prev) => ({ ...prev, [movieId]: score }));
    // Rating automatically adds to watched
    setWatched((prev) => new Set(prev).add(movieId));
    if (user) {
      await userService.submitRating(movieId, score);
    }
  };

  const updatePreferences = async (genres, moods) => {
    if (user) {
      await userService.updateInterests(genres, moods);
      setUser((prev) => ({ ...prev, genres, moods }));
    } else {
      setGuestGenres(genres);
      setGuestMoods(moods);
      localStorage.setItem('cinetail_guest_genres', JSON.stringify(genres));
      localStorage.setItem('cinetail_guest_moods', JSON.stringify(moods));
    }
  };

  const activeGenres = user ? user.genres : guestGenres;
  const activeMoods = user ? user.moods : guestMoods;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        favourites,
        watched,
        ratings,
        activeGenres,
        activeMoods,
        login,
        register,
        logout,
        toggleFavourite,
        toggleWatched,
        setMovieRating,
        updatePreferences,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
