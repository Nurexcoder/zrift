from fastapi import APIRouter
from pydantic import BaseModel
from app.core.intent import extract_intent, SearchIntent
from app.core.vector_store import embed, collection


router = APIRouter(prefix="/search", tags=["search"])

class SearchRequest (BaseModel):
    query : str
    limit: int =5


class Product(BaseModel):
    title: str
    price: float
    rating: float
    category: str
    brand: str
    availability: str
    thumbnail: str
    similarity_score: float


class SearchResponse(BaseModel):
    products: list[Product]
    intent: SearchIntent
    total_found: int


def build_filters(intent: SearchIntent) ->dict | None:
    filters =[]

    if intent.budget_max:
        filters.append({"price": {"$lte":intent.budget_max}})
    if intent.budget_min:
        filters.append({"price": {"$gte":intent.budget_min}})
    if intent.min_rating:
        filters.append({"rating": {"$gte":intent.min_rating}})
    if intent.in_stock_only:
        filters.append({"availability":{"$eq": "In Stock"}})
    if intent.category_hints:
        filters.append({"category": {"$in" : intent.category_hints}})
    
    if len(filters) == 0:
        return None
    if len(filters) == 1:
        return filters[0]
    return {"$and":filters}



@router.post("/", response_model=SearchResponse)
def search(request:SearchRequest):
    # Step 1 - Extract intent from natural language
    intent = extract_intent(request.query)

    # Step 2 - Embed only the vibe keywords (cleaner signal)
    query_vector = embed(intent.vibe)
    
    # Step 3 - Build metadata filters
    filters = build_filters(intent)
    
    # Step 4 - Hybrid search
    results = collection.query(
        query_embeddings=[query_vector],
        where=filters,
        n_results=request.limit,
        include=["documents", "metadatas", "distances"]
    )

    # Step 5 - shape into response

    products =[]

    for meta, dist in zip(
        results["metadatas"][0],
        results["distances"][0]
    ) :
        products.append(
            Product(
                title=meta["title"],
                price=meta["price"],
                rating=meta["rating"],
                category=meta["category"],
                brand=meta.get("brand", ""),
                availability=meta["availability"],
                thumbnail=meta["thumbnail"],
                similarity_score=dist
            )
        )

    return SearchResponse(
        products=products,
        intent=intent,
        total_found=len(products)
    )
