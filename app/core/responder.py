from pydantic import BaseModel
from openai import OpenAI
from app.core.config import settings
from app.core.intent import SearchIntent


class ProductPick(BaseModel):
    product_title: str
    reason: str
    highlight: str
    

class BotResponse(BaseModel):
    message: str
    picks: list[ProductPick]
    follow_up: str | None

openai_client = OpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """
You are Zrift, a warm and helpful shopping assistant.

You will be given:
- The user's original query
- What they are looking for (intent)
- A list of matching products

Your job is to write a natural, conversational response recommending the best options.


Rules:

- Be warm and friendly, like a knowledgeable friend - not a robot
- Pick 2-3 standout products and explain WHY the fit
- Mention price naturally, not a list format
- If it is a gift, acknowledge the occasion and recipient
- End with exactly ONE follow-up question to help refine results
- Never list all products robotically - be selective and opinionated
- If no products match well, be honest and suggest broadening the search
- Keep message under 120 words
- pick must use exact product titles from list provided
"""


def build_prompt(query: str, intent:SearchIntent, products: list[dict] )->str:
    product_lines = ""
    for i,p in enumerate(products, 1):
        product_lines +=f"""
        Product {i}:
          Name      : {p['title']}
          Price     : ${p['price']}
          Category  : {p['category']}
          Brand     : {p['brand']}
          Rating    : {p['rating']}/
          Stock     : {p['availability']}

        """

        return f"""
        User query : "{query}"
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


# ── main function ──────────────────────────────────────────
def generate_response(
    query: str,
    intent: SearchIntent,
    products: list[dict]
) -> BotResponse:

    # If no products found, return a friendly fallback
    if not products:
        return BotResponse(
            message="I couldn't find anything matching that right now. Try broadening your search — maybe a higher budget or different category?",
            picks=[],
            follow_up="What's the most important thing you're looking for?"
        )

    response = openai_client.beta.chat.completions.parse(
        model=settings.openai_chat_model,   # gpt-4o-mini from config
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_prompt(query, intent, products)}
        ],
        response_format=BotResponse         # enforces schema via structured outputs
    )

    return response.choices[0].message.parsed



# ── quick test ─────────────────────────────────────────────
if __name__ == "__main__":
    from app.core.intent import extract_intent

    # Fake products to test without hitting ChromaDB
    fake_products = [
        {
            "title": "Chanel Coco Noir Eau De",
            "price": 129.99,
            "category": "fragrances",
            "brand": "Chanel",
            "rating": 4.26,
            "availability": "In Stock"
        },
        {
            "title": "Red Lipstick",
            "price": 12.99,
            "category": "beauty",
            "brand": "Chic Cosmetics",
            "rating": 4.36,
            "availability": "In Stock"
        },
        {
            "title": "Eyeshadow Palette with Mirror",
            "price": 19.99,
            "category": "beauty",
            "brand": "Glamour Beauty",
            "rating": 4.1,
            "availability": "In Stock"
        }
    ]

    query = "something pretty under $200 for my girl bestfriend"
    intent = extract_intent(query)
    result = generate_response(query, intent, fake_products)

    print(f"\nMessage:\n{result.message}")
    print(f"\nPicks:")
    for pick in result.picks:
        print(f"  - {pick.product_title}: {pick.reason} ({pick.highlight})")
    print(f"\nFollow-up: {result.follow_up}")