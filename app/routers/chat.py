# app/routers/chat.py
# Single endpoint the frontend calls for the full chat experience
# Combines: intent extraction → vector search → response generation

from fastapi import APIRouter
from pydantic import BaseModel
from app.core.intent import extract_intent, SearchIntent
from app.core.vector_store import embed, collection
from app.core.responder import generate_response, BotResponse, ProductPick
from app.routers.search import build_filters, Product

router = APIRouter(prefix="/chat", tags=["Chat"])

# ── request schema ────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: str       # "user" or "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []   # empty on first message, grows with each turn
    limit: int = 5

# ── response schema ────────────────────────────────────────────
class ChatResponse(BaseModel):
    message: str                  # natural language reply
    picks: list[ProductPick]      # 2-3 highlighted products with reasoning
    follow_up: str | None         # suggested next question
    products: list[Product]       # full product list for rendering cards
    intent: SearchIntent          # what the bot understood (useful for debugging)

# ── endpoint ──────────────────────────────────────────────────
@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest):

    # convert ChatMessage objects to plain dicts for intent extractor
    history_dicts = [{"role": m.role, "content": m.content} for m in request.history]

    # Step 1 — extract intent from message + history
    # history lets it understand follow-ups like "she doesn't wear makeup"
    intent = extract_intent(request.message, history_dicts)

    # Step 2 — embed only the vibe keywords (cleaner search signal)
    query_vector = embed(intent.vibe)

    # Step 3 — build metadata filters from intent (price, stock, rating, category)
    filters = build_filters(intent)

    # Step 4 — search ChromaDB
    results = collection.query(
        query_embeddings=[query_vector],
        where=filters,
        n_results=request.limit,
        include=["metadatas", "distances"]
    )

    # Step 5 — shape raw ChromaDB results into Product objects
    products = []
    for meta, dist in zip(results["metadatas"][0], results["distances"][0]):
        products.append(Product(
            title=meta["title"],
            price=meta["price"],
            rating=meta["rating"],
            category=meta["category"],
            brand=meta.get("brand", ""),
            availability=meta["availability"],
            thumbnail=meta["thumbnail"],
            similarity_score=round(1 - dist, 3)
        ))

    # Step 6 — convert Product objects to plain dicts for responder
    products_dicts = [p.model_dump() for p in products]

    # Step 7 — generate natural language response
    bot = generate_response(request.message, intent, products_dicts)

    return ChatResponse(
        message=bot.message,
        picks=bot.picks,
        follow_up=bot.follow_up,
        products=products,
        intent=intent
    )
