import axios from 'axios';

const api = axios.create({
  baseURL: `${(import.meta.env.VITE_API_URL || '').replace(/\/$/, '')}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('cinetail_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const movieService = {
  // Recommendation feed (long-tail focused, mixed)
  getRecommendationFeed: (params = {}) => api.get('/recommendations/feed', { params }),
  // Backward compat alias
  getBalancedFeed: (params = {}) => api.get('/recommendations/feed', { params }),

  // Browse full catalog (27K+ movies with pagination)
  browseCatalog: (params = {}) => api.get('/movies/browse', { params }),

  // Genre-specific browsing (all movies in genre, paginated)
  browseGenre: (genre, params = {}) => api.get(`/movies/genre/${genre}`, { params }),

  // Recommendation genre (underrated picks for a genre)
  getByGenre: (genre, topK = 30) => api.get(`/recommendations/genre/${genre}`, { params: { top_k: topK } }),

  getSimilar: (movieId, topK = 12) => api.get(`/recommendations/similar/${movieId}`, { params: { top_k: topK } }),
  getMovieDetails: (movieId) => api.get(`/movies/${movieId}`),
  searchMovies: (query, limit = 20) => api.get('/movies/search', { params: { q: query, limit } }),
  getGenres: () => api.get('/movies/genres'),
  getCatalogStats: () => api.get('/movies/stats'),
  getMoods: () => api.get('/movies/moods'),
  getEvaluationMetrics: () => api.get('/analytics/evaluation'),
  sendChatMessage: (message, history = []) => api.post('/chat', { message, history }),
};

export const userService = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getProfile: () => api.get('/auth/me'),
  getInterests: () => api.get('/user/interests'),
  updateInterests: (genres, moods) => api.put('/user/interests', { genres, moods }),
  getFavourites: () => api.get('/user/favourites'),
  addFavourite: (movieId) => api.post('/user/favourites', { movieId }),
  removeFavourite: (movieId) => api.delete(`/user/favourites/${movieId}`),
  getWatched: () => api.get('/user/watched'),
  markWatched: (movieId) => api.post('/user/watched', { movieId }),
  unmarkWatched: (movieId) => api.delete(`/user/watched/${movieId}`),
  getRatings: () => api.get('/user/ratings'),
  submitRating: (movieId, rating) => api.post('/user/ratings', { movieId, rating }),
  deleteRating: (movieId) => api.delete(`/user/ratings/${movieId}`),
};

export default api;
