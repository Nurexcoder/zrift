import json
import chromadb
from openai import OpenAI
from dotenv import load_dotenv
from app.core.config import settings

# Load environment variables from .env file

# ── clients ────────────────────────────────────────────────
openai_client = OpenAI(api_key=settings.openai_api_key)
chroma_client = chromadb.PersistentClient(path="./db")
collection = chroma_client.get_or_create_collection(name="products")

# ── helpers ────────────────────────────────────────────────
def product_to_text(p):
    reviews = " ".join(r["comment"] for r in p.get("reviews", []))
    tags = ', '.join(p.get('tags', []))
    brand = f"by {p['brand']}" if p.get('brand') else ""
    return (
        f"{p['title']} {brand}, a {p['category']} product. "
        f"{p['description']} "
        f"Keywords: {tags}. "
        f"Customers say: {reviews}"
    ).strip()

def build_metadata(p):
    return {
        "price":        p["price"],
        "discount":     p["discountPercentage"],
        "rating":       p["rating"],
        "stock":        p["stock"],
        "min_order":    p["minimumOrderQuantity"],
        "availability": p["availabilityStatus"],
        "category":     p["category"],
        "brand":        p.get("brand", ""),
        "return_policy":p["returnPolicy"],
        "shipping":     p["shippingInformation"],
        "warranty":     p["warrantyInformation"],
        "title":        p["title"],
        "thumbnail":    p["thumbnail"],
        "sku":          p["sku"],
    }

def embed(text):
    response = openai_client.embeddings.create(
        input=text,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding

# ── main ───────────────────────────────────────────────────
def index_products(batch_size=50):
    with open("dataset/products.json", encoding="utf-8") as f:
        products = json.load(f)

    print(f"Indexing {len(products)} products...")

    for i in range(0, len(products), batch_size):
        batch = products[i:i + batch_size]

        ids       = [str(p["id"]) for p in batch]
        texts     = [product_to_text(p) for p in batch]
        metadatas = [build_metadata(p) for p in batch]
        embeddings = [embed(t) for t in texts]

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        print(f"  OK Indexed {min(i + batch_size, len(products))}/{len(products)}")

    print("Done.")

if __name__ == "__main__":
    index_products()
