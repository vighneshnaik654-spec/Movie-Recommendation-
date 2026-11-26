import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.database import init_db
from app.api.routes_auth import router as auth_router
from app.api.routes_user import router as user_router
from app.api.routes_movies import router as movies_router, get_recommender
from app.api.routes_recommend import router as recommend_router
from app.api.routes_chat import router as chat_router
from app.api.routes_eval import router as eval_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite schema
    print("Initializing SQLite database tables...")
    init_db()

    # Pre-warm recommender engine
    print("Pre-warming recommendation engine...")
    get_recommender()
    print("FastAPI application startup ready.")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Full-Stack AI-Powered Long-Tail Movie Discovery Platform",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(user_router, prefix=settings.API_V1_STR)
app.include_router(movies_router, prefix=settings.API_V1_STR)
app.include_router(recommend_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(eval_router, prefix=settings.API_V1_STR)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "long_tail_focus": True
    }


# Mount frontend dist static files for single-port serving
frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "frontend", "dist")
frontend_dist = os.path.normpath(frontend_dist)
if os.path.exists(frontend_dist):
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
