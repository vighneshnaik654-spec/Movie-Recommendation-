import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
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
  getBalancedFeed: (params = {}) => api.get('/recommendations/feed', { params }),
  getLongTail: (params = {}) => api.get('/recommendations/long-tail', { params }),
  getHighlyRated: (params = {}) => api.get('/recommendations/highly-rated', { params }),
  getByGenre: (genre, topK = 12) => api.get(`/recommendations/genre/${genre}`, { params: { top_k: topK } }),
  getSimilar: (movieId, topK = 12) => api.get(`/recommendations/similar/${movieId}`, { params: { top_k: topK } }),
  getMovieDetails: (movieId) => api.get(`/movies/${movieId}`),
  searchMovies: (query) => api.get('/movies/search', { params: { q: query } }),
  getGenres: () => api.get('/movies/genres'),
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
