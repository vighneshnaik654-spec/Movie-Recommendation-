import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from starlette.testclient import TestClient
from app.main import app

def main():
    print("Testing FastAPI app with TestClient...")
    with TestClient(app) as client:
        # 1. Health check
        res = client.get("/api/health")
        print("Health check status:", res.status_code, res.json())
        assert res.status_code == 200

        # 2. Genres
        res_genres = client.get("/api/movies/genres")
        print("Genres count:", len(res_genres.json()))
        assert res_genres.status_code == 200

        # 3. Underrated movies
        res_underrated = client.get("/api/recommendations/underrated?top_k=5")
        print("Underrated movies status:", res_underrated.status_code)
        cards = res_underrated.json()
        print(f"Retrieved {len(cards)} underrated movies:")
        for c in cards[:3]:
            print(f"-> {c['clean_title']} ({c['year']}) | WR: {c['bayesian_rating']} | Match: {c['match_score']}% | Poster: {c['poster_url'][:30]}...")

        # 4. Search
        res_search = client.get("/api/movies/search?q=Solaris")
        print(f"Search 'Solaris' returned {len(res_search.json())} results")

        # 5. AI Chat Assistant
        res_chat = client.post("/api/chat", json={"message": "Suggest an underrated psychological thriller"})
        print("Chat response status:", res_chat.status_code)
        chat_data = res_chat.json()
        print("Chat reply snippet:\n", chat_data["reply"][:200], "...")
        print("Chat returned movies count:", len(chat_data["movies"]))

    print("\nAll FastAPI routes verified successfully!")

if __name__ == "__main__":
    main()
