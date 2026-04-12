# app/core/intent.py

from pydantic import BaseModel
from openai import OpenAI
from app.core.config import settings

# ── schema ────────────────────────────────────────────────────
class SearchIntent(BaseModel):
    vibe: str
    budget_max: float | None
    budget_min: float | None
    category_hints: list[str]
    occasion: str | None
    recipient: str | None
    in_stock_only: bool
    min_rating: float | None
    brand: str | None

# ── client ────────────────────────────────────────────────────
openai_client = OpenAI(api_key=settings.openai_api_key)

# ── prompt ────────────────────────────────────────────────────
SYSTEM_PROMPT = """
You are an expert shopping assistant. Your job is to analyze a user's query and extract structured search intent.

If there is conversation history, use it to understand follow-up messages.
For example: if history has "pretty gifts under $200" and current message is
"she doesn't wear makeup" — remove beauty from category_hints.

Return a JSON object with the following fields:
- vibe: 3-5 keywords describing the product feel/type
- budget_max: max price (float)
- budget_min: min price (float)
- category_hints: list of relevant categories
- occasion: birthday, anniversary, date night, gift, etc.
- recipient: who it's for
- in_stock_only: true/false
- min_rating: minimum rating (float)
- brand: preferred brand

Available categories: beauty, fragrances, furniture, groceries
If a field is not present, return null.
"""

# ── extractor ─────────────────────────────────────────────────
# history = list of {"role": "user"/"assistant", "content": "..."}
# Only last 4 messages passed to keep token usage low
def extract_intent(query: str, history: list[dict] = []) -> SearchIntent:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # inject last 4 messages of history for context
    for msg in history[-4:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": query})

    response = openai_client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        messages=messages,
        response_format=SearchIntent
    )
    return response.choices[0].message.parsed


