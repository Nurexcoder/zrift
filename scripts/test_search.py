import os
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# ── clients ────────────────────────────────────────────────
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
chroma_client = chromadb.PersistentClient(path="./db")
collection = chroma_client.get_collection("products")

# ── embed query ────────────────────────────────────────────
def embed(text):
    response = openai_client.embeddings.create(
        input=text,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding

# ── raw search ─────────────────────────────────────────────
def search(query, max_price=None, min_rating=None, category=None, n=5):
    print(f"\nQuery: '{query}'")
    print(f"Filters: price<={max_price}, rating>={min_rating}, category={category}")
    print("-" * 50)

    # build filters
    filters = []
    if max_price:
        filters.append({"price": {"$lte": max_price}})
    if min_rating:
        filters.append({"rating": {"$gte": min_rating}})
    if category:
        filters.append({"category": {"$eq": category}})

    where = {"$and": filters} if len(filters) > 1 else filters[0] if filters else None

    results = collection.query(
        query_embeddings=[embed(query)],
        where=where,
        n_results=n,
        include=["metadatas", "distances", "documents"]
    )

    for i, (meta, dist) in enumerate(zip(
        results["metadatas"][0],
        results["distances"][0]
    )):
        score = round(1 - dist, 3)   # convert distance to similarity score
        print(f"\n#{i+1} {meta['title']}")
        print(f"     Category : {meta['category']}")
        print(f"     Brand    : {meta['brand']}")
        print(f"     Price    : ${meta['price']}")
        print(f"     Rating   : {meta['rating']}/5")
        print(f"     Stock    : {meta['availability']}")
        print(f"     Score    : {score}")   # 1.0 = perfect match, 0.0 = no match

# ── test cases ─────────────────────────────────────────────
if __name__ == "__main__":

    # Test 1 — the main use case
    search("pretty gift for my girl bestfriend", max_price=200)

    # Test 2 — vague query, no filters
    search("something for a date night")

    # Test 3 — category specific
    search("smell good", category="fragrances")

    # Test 4 — budget tight
    search("cheap makeup", max_price=15)

    # Test 5 — quality focused
    search("highly rated perfume", min_rating=4.0)

    # Test 6 — bad query (what happens with irrelevant input)
    search("gaming laptop under 500")
