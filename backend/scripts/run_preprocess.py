import os
import sys

# Ensure backend root is in PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.engine.preprocessor import MovieLensPreprocessor

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_dir = os.path.join(base_dir, "data", "raw")
    processed_dir = os.path.join(base_dir, "data", "processed")

    print(f"Starting MovieLens data pipeline...")
    print(f"Raw data: {raw_dir}")
    print(f"Processed destination: {processed_dir}")

    preprocessor = MovieLensPreprocessor(raw_dir, processed_dir)
    # Using chunksize 2,500,000 for fast I/O throughput
    summary = preprocessor.process_and_cache(chunksize=2_500_000, max_cf_users=5_000)
    print("\n Pipeline execution completed successfully.")

if __name__ == "__main__":
    main()
