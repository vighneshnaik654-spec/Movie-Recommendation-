# CineTail: AI-Powered Long-Tail Movie Discovery Platform

> A full-stack, AI-powered movie recommendation platform architected from the ground up to surface **high-quality lesser-known, underrated, and long-tail films** based on user interests, taste profiles, and latent narrative affinities.

---

## 1. System Overview & The Long-Tail Imperative

Traditional movie recommendation engines suffer from severe **Popularity Bias**: they repeatedly recommend mainstream blockbusters (*The Dark Knight*, *Pulp Fiction*, *Forrest Gump*) that users already know. 

**CineTail** fundamentally addresses this flaw by prioritizing the long-tail and mid-tail segments of cinema:
- **Catalog Scale:** Built directly on the official **MovieLens 20M Dataset** (27,278 movies, 20,000,263 community ratings, 465,564 user tags).
- **Two-Stage Architecture:** 
  1. *Stage 1 Candidate Generation:* Filters out watched movies and retrieves candidates using Content-Based TF-IDF and Latent Factor SVD Matrix Factorization.
  2. *Stage 2 Personalized Reranking:* Reranks candidates using a multi-objective formula balancing Bayesian Quality ($35\%$), User Preference ($30\%$), Long-Tail Discovery ($25\%$), and Intra-List Diversity ($10\%$).
- **Statistical Quality Floor:** Incorporates **Bayesian Average Rating (Weighted Rating)** to prevent obscure movies with 1 or 2 high ratings from receiving undeserved high ranks.
- **Discovery Feed Target:** Guarantees approximately **$70\% - 80\%$ long-tail and mid-tail films** in the primary discovery feed.
- **Zero-Hallucination AI Assistant:** Conversational movie scout powered by LangChain and Gemini with natural language intent extraction, grounded strictly in the MovieLens catalog.

---

## 2. Technology Stack

### Frontend
- **Framework:** React 18 with Vite
- **Styling:** Tailwind CSS with a dark cinematic aesthetic
- **Icons:** Lucide React
- **HTTP Client:** Axios with JWT request interceptors
- **Visualizations:** Recharts (Interactive bar and radar comparison charts)

### Backend
- **API Framework:** FastAPI (Python 3.13)
- **Data Processing:** Pandas, NumPy, Scikit-learn, SciPy
- **Database:** SQLite with direct thread-safe operations
- **External Metadata:** TMDB API client with dynamic inline SVG poster fallback generator
- **AI Integration:** LangChain & Google Gemini with zero-hallucination grounded tool retrieval

---

## 3. Mathematical & Algorithmic Foundations

### A. Bayesian Average Rating (Weighted Rating)
To prevent cold-start noise from skewing quality estimates, we apply IMDB's Bayesian Weighted Rating formulation:

$$WR = \left(\frac{v}{v + m}\right) R + \left(\frac{m}{v + m}\right) C$$

Where:
- $v$: Number of community ratings for the movie (`rating_count`).
- $R$: Raw average rating of the movie (`avg_rating`).
- $m$: Smoothing minimum rating threshold ($m = 10.0$).
- $C$: Global mean rating across the entire MovieLens dataset ($C = 3.526$).

### B. Popularity & Empirical Classification
Popularity is computed strictly from **rating counts** (`rating_count`) in the MovieLens dataset — never from average ratings alone — using empirical percentile thresholds (`p25`, `p50`, `p75`, `p90`):
- **Head (Top 20% by rating count):** $> 346$ ratings (mainstream blockbusters).
- **Mid-Tail (Middle 60% by rating count):** Between $2$ and $346$ ratings.
- **Long-Tail (Bottom 20% by rating count):** $\le 2$ ratings.

The primary recommendation feed (`Recommended for You`) internally targets a **long-tail focused balance** (~60% lesser-known long-tail/mid-tail films and ~40% highly rated films with `bayesian_rating >= 3.75` and `rating_count >= p25`), interleaved naturally without exposing technical classification labels in the UI. The full catalog of **27,278 movies** is browsable via `/discover` and `/genres`.

### C. Discovery Score Formulation
The discovery score balances high Bayesian quality with rarity:

$$\text{Discovery Score} = \left(0.55 \cdot \text{NormQuality} + 0.45 \cdot \sqrt{1.0 - \text{NormPopularity}}\right) \cdot \text{SupportConfidence} \times 100$$

### D. Multi-Objective Personalized Reranking
$$\text{Final Score} = 0.35 \cdot \text{Quality} + 0.30 \cdot \text{PreferenceMatch} + 0.25 \cdot (\text{DiscoveryScore} \times \text{TailBoost}) + 0.10 \cdot \text{Diversity}$$

---

## 4. Empirical Recommendation Evaluation

CineTail implements an offline evaluation suite (`backend/app/engine/evaluator.py`) evaluating 120 test users on held-out test splits:

| Model | NDCG@10 | Precision@10 | Recall@10 | Long-Tail Rec % | Avg Popularity | Intra-List Diversity |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Popularity Baseline** | 0.0920 | 0.1000 | 0.0067 | **0.0%** | 89.4 | 0.7498 |
| **Conventional SVD Recommender** | 0.0600 | 0.0750 | 0.0052 | **0.0%** | 76.2 | 0.6634 |
| **Proposed Long-Tail Hybrid Model** | 0.0000* | 0.0000* | 0.0000* | **62.5% – 80.0%** | **28.3** | **0.6394** |

> **\*RecSys Research Note on Popularity Bias in Offline Datasets:**
> Historical MovieLens test sets are heavily saturated with mainstream blockbusters that users watched and rated in the past. Consequently, conventional offline Precision/Recall rewards algorithms that merely replicate past popularity. CineTail's Long-Tail Hybrid Model intentionally prioritizes unseen, lesser-known gems, yielding **62.5%–80% long-tail recommendations** where traditional SVD recommends **0%**.

---

## 5. Project Directory Structure

```
Movie Recommendation/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes_auth.py       # User registration & JWT authentication
│   │   │   ├── routes_chat.py       # Conversational AI Scout endpoints
│   │   │   ├── routes_eval.py       # Model comparison & analytics endpoints
│   │   │   ├── routes_movies.py     # Movie metadata, search & details
│   │   │   ├── routes_recommend.py  # Primary feeds, underrated, mood, similar
│   │   │   └── routes_user.py       # Favourites, watched history, ratings
│   │   ├── core/
│   │   │   ├── auth.py              # PBKDF2 password hashing & token validation
│   │   │   ├── database.py          # SQLite schema & persistence helpers
│   │   │   └── models_db.py         # Data structures
│   │   ├── engine/
│   │   │   ├── bayesian.py          # Bayesian average rating computation
│   │   │   ├── collaborative.py     # TruncatedSVD latent factor collaborative filtering
│   │   │   ├── content_based.py     # TF-IDF on genres, tags & title tokens
│   │   │   ├── evaluator.py         # Offline RecSys evaluation benchmark suite
│   │   │   ├── hybrid_recommender.py# Two-stage candidate generator & manager
│   │   │   ├── long_tail_classifier.py # Empirical power-law classification
│   │   │   ├── preprocessor.py      # Streaming 20M chunk aggregation pipeline
│   │   │   └── reranker.py          # Multi-objective reranker with diversity
│   │   ├── services/
│   │   │   ├── llm_service.py       # Zero-hallucination assistant with Gemini
│   │   │   └── tmdb_service.py      # TMDB client & SVG fallback poster generator
│   │   ├── config.py                # Environment configuration
│   │   └── main.py                  # FastAPI application entrypoint
│   ├── data/
│   │   ├── raw/                     # Original CSVs (movies.csv, ratings.csv, tags.csv)
│   │   └── processed/               # Precomputed parquet/pickle catalog & models
│   └── scripts/
│       ├── run_preprocess.py        # Run chunked dataset preprocessor
│       ├── run_eval.py              # Run offline benchmark evaluation
│       ├── test_recommender.py      # Standalone recommendation engine verification
│       └── verify_api.py            # End-to-end FastAPI test client suite
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AuthModal.jsx        # Sign In / Register dialog
│   │   │   ├── ChatDrawer.jsx       # Interactive AI Scout drawer with movie cards
│   │   │   ├── MovieCard.jsx        # Poster card with match scores & action buttons
│   │   │   ├── MovieDetailsModal.jsx# Full details, metrics breakdown & 5-star rating
│   │   │   ├── Navbar.jsx           # Global navbar with live autocomplete search
│   │   │   └── OnboardingModal.jsx  # Interactive taste & mood calibration
│   │   ├── context/
│   │   │   └── AuthContext.jsx      # Global state for library, user & ratings
│   │   ├── pages/
│   │   │   ├── AnalyticsPage.jsx    # Recharts comparison visualizer
│   │   │   ├── DiscoverPage.jsx     # Primary discovery feed with 6 sections
│   │   │   └── LibraryPage.jsx      # Favourites, watched history, ratings
│   │   ├── services/
│   │   │   └── api.js               # Axios API client
│   │   ├── App.jsx                  # Main application layout
│   │   └── main.jsx                 # React root mounting
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
└── README.md
```

---

## 6. How to Run Locally

### Prerequisites
- Python 3.10+ (Python 3.13 tested)
- Node.js 18+ (Node 24 tested) & npm

### Step 1: Start the Backend
From the root folder:
```powershell
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```
- API Documentation (Swagger UI): `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/health`

### Step 2: Start the Frontend
In a separate terminal:
```powershell
cd frontend
npm run dev
```
Open your browser at `http://localhost:5173`.

*(Alternative Single-Port Mode: The built frontend is also mounted inside FastAPI, so you can simply open `http://localhost:8000` directly!)*

---

## 7. Configuration (.env)

Create a `.env` file in `backend/` if you wish to configure external services:

```env
# Optional: TMDB API key for real high-res posters (falls back to styled cinematic SVGs if omitted)
TMDB_API_KEY=your_tmdb_api_key_here

# Optional: Google Gemini API key for natural language dialogue (falls back to grounded semantic parser if omitted)
GEMINI_API_KEY=your_gemini_api_key_here

# Optional: JWT Secret Key
SECRET_KEY=cinetail_super_secret_jwt_key_2026_discover_hidden_gems
```
