import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    # Preferences stored as JSON strings
    preferred_genres = Column(Text, default="[]")
    preferred_moods = Column(Text, default="[]")
    preferred_categories = Column(Text, default="[]")

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    favourites = relationship("UserFavourite", back_populates="user", cascade="all, delete-orphan")
    watched_movies = relationship("UserWatched", back_populates="user", cascade="all, delete-orphan")
    ratings = relationship("UserRating", back_populates="user", cascade="all, delete-orphan")

    def get_genres(self):
        try:
            return json.loads(self.preferred_genres or "[]")
        except:
            return []

    def get_moods(self):
        try:
            return json.loads(self.preferred_moods or "[]")
        except:
            return []


class UserFavourite(Base):
    __tablename__ = "user_favourites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, index=True, nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="favourites")
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="_user_favourite_uc"),)


class UserWatched(Base):
    __tablename__ = "user_watched"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, index=True, nullable=False)
    watched_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="watched_movies")
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="_user_watched_uc"),)


class UserRating(Base):
    __tablename__ = "user_ratings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, index=True, nullable=False)
    rating = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="ratings")
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="_user_rating_uc"),)
