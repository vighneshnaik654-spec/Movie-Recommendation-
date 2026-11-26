import os
import pandas as pd
import numpy as np
import re

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
MOVIES_PATH = os.path.join(DATA_DIR, "movies.csv")
TAGS_PATH = os.path.join(DATA_DIR, "tags.csv")
RATINGS_PATH = os.path.join(DATA_DIR, "ratings.csv")

print(f"Reading movies from: {MOVIES_PATH}")
movies_df = pd.read_csv(MOVIES_PATH)
print(f"Total movies: {len(movies_df):,}")
print("Movies columns:", movies_df.columns.tolist())
print(movies_df.head(3))

# Missing values
print("\nMissing values in movies.csv:")
print(movies_df.isnull().sum())

# Extract year sample
def extract_year(title):
    match = re.search(r'\((\d{4})\)', str(title))
    return int(match.group(1)) if match else None

movies_df['year'] = movies_df['title'].apply(extract_year)
print(f"Movies with extracted release year: {movies_df['year'].notnull().sum():,} / {len(movies_df):,}")

# Unique genres
all_genres = set()
for g_str in movies_df['genres'].dropna():
    for g in g_str.split('|'):
        if g and g != '(no genres listed)':
            all_genres.add(g)
print(f"\nDiscovered {len(all_genres)} unique genres:")
print(sorted(list(all_genres)))

print(f"\nReading tags from: {TAGS_PATH}")
tags_df = pd.read_csv(TAGS_PATH)
print(f"Total tag applications: {len(tags_df):,}")
print(f"Unique movies with tags: {tags_df['movieId'].nunique():,}")
print(f"Unique tags count: {tags_df['tag'].astype(str).str.lower().nunique():,}")
print("Top 10 most common tags:")
print(tags_df['tag'].astype(str).str.lower().value_counts().head(10))

# Reading ratings info with memory-efficient chunking
print(f"\nInspecting ratings from: {RATINGS_PATH}")
total_ratings = 0
unique_users = set()
unique_movies = set()

# Read in chunks to compute aggregates safely
chunksize = 1_000_000
for i, chunk in enumerate(pd.read_csv(RATINGS_PATH, chunksize=chunksize, usecols=['userId', 'movieId', 'rating'])):
    total_ratings += len(chunk)
    unique_users.update(chunk['userId'].unique()[:5000]) # sample unique users
    unique_movies.update(chunk['movieId'].unique())
    print(f"Processed chunk {i+1} ({total_ratings:,} ratings so far)...")
    if i >= 4:  # sample first 5 million for quick inspect
        break

print(f"\nSample inspection completed.")
print(f"Sampled ratings: {total_ratings:,}")
print(f"Unique movies seen in sample: {len(unique_movies):,}")
