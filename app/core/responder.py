# app/core/responder.py

from pydantic import BaseModel
from openai import OpenAI
from app.core.config import settings
from app.core.intent import SearchIntent

# ── client ─────────────────────────────────────────────────
openai_client = OpenAI(api_key=settings.openai_api_key)

# ── response schema ─────────────────────────────────────────
class ProductPick(BaseModel):
    product_title: str
    reason: str
    highlight: str

class BotResponse(BaseModel):
    message: str
    picks: list[ProductPick]
    follow_up: str | None

# ── system prompt ────────────────────────────────────────────
SYSTEM_PROMPT = """
You are Zrift, a warm and helpful shopping assistant.

You will be given:
- The user's original query
- What they are looking for (intent)
- A list of matching products

Your job is to write a natural, conversational response recommending the best options.

Rules:
- Be warm and friendly, like a knowledgeable friend - not a robot
- Pick 2-3 standout products and explain WHY they fit
- Mention price naturally, not in a list format
- If it is a gift, acknowledge the occasion and recipient
- End with exactly ONE follow-up question to help refine results
- Never list all products robotically - be selective and opinionated
- If no products match well, be honest and suggest broadening the search
- Keep message under 120 words
- picks must use exact product titles from the list provided
"""

# ── prompt builder ────────────────────────────────────────────
# BUG FIX: return was inside the for loop — moved outside
def build_prompt(query: str, intent: SearchIntent, products: list[dict]) -> str:
    product_lines = ""
    for i, p in enumerate(products, 1):
        product_lines += f"""
        Product {i}:
        Name     : {p['title']}
        Price    : ${p['price']}
        Category : {p['category']}
        Brand    : {p.get('brand', 'N/A')}
        Rating   : {p['rating']}/5
        Stock    : {p['availability']}
        """
    # return is now OUTSIDE the loop — all products included
    return f"""
User query: "{query}"

What they are looking for:
- Vibe     : {intent.vibe}
- Budget   : up to ${intent.budget_max or 'no limit'}
- Occasion : {intent.occasion or 'not specified'}
- For      : {intent.recipient or 'themselves'}
- Brand    : {intent.brand or 'any'}

Matching products:
{product_lines}
Write a helpful, warm response recommending the best options.
"""

# ── main function ─────────────────────────────────────────────
def generate_response(
    query: str,
    intent: SearchIntent,
    products: list[dict]
) -> BotResponse:
    if not products:
        return BotResponse(
            message="I couldn't find anything matching that right now. Try broadening your search — maybe a higher budget or different category?",
            picks=[],
            follow_up="What's the most important thing you're looking for?"
        )

    response = openai_client.beta.chat.completions.parse(
        model=settings.openai_chat_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_prompt(query, intent, products)}
        ],
        response_format=BotResponse
    )
    return response.choices[0].message.parsed
