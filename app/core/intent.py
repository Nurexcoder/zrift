import os
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


 # 1. Define the intent schema (what we want to extract)
class SearchIntent(BaseModel):
    vibe:str 
    budget_max: float | None
    budget_min: float |None
    category_hints: list[str]
    occasion: str | None
    recipient: str | None
    in_stock_only: bool
    min_rating: float | None
    brand: str | None


# OpenAI client to extract intent
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# System Prompt

SYSTEM_PROMPT = """
You are an expert shopping assistant. Your job is to analyze a user's query and extract structured search intent.

Return a JSON object with the following fields:
- vibe: short description of the mood/style
- budget_max: max price (float)
- budget_min: min price (float)
- category_hints: list of categories
- occasion: birthday, anniversary, date night, etc.
- recipient: who it's for
- in_stock_only: true/false
- min_rating: minimum rating (float)
- brand: preferred brand

If a field is not present in the query, return null.

Examples:

Query: "something pretty under $200 for my girl bestfriend"
{
  "vibe": "pretty",
  "budget_max": 200,
  "budget_min": null,
  "category_hints": [],
  "occasion": null,
  "recipient": "girl bestfriend",
  "in_stock_only": true,
  "min_rating": null,
  "brand": null
}

Query: "smell good for date night"
{
  "vibe": "smell good",
  "budget_max": null,
  "budget_min": null,
  "category_hints": ["fragrances"],
  "occasion": "date night",
  "recipient": null,
  "in_stock_only": true,
  "min_rating": null,
  "brand": null
}
"""

def extract_intent(query: str) -> SearchIntent:
    response = openai_client.chat.completions.parse(
        model="gpt-4o-mini",
        messages=[
            {"role":"system","content":SYSTEM_PROMPT},
            {"role":"user", "content":query}
        ],
        response_format=SearchIntent
    )

    return response.choices[0].message.parsed



if __name__ =="__main__" :
    q =  input("What are you looking for?")
    intent = extract_intent(q)

    print(f"\n Query: {q}")
    print(f"\n Intent: {intent}")
    print(f"Vibe : {intent.vibe}")
    print(f"Budget : max=${intent.budget_max}, min=${intent.budget_min}")
    print(f"Categories : {intent.category_hints}")
    print(f"Occasion : {intent.occasion}")
    print(f"Recipient : {intent.recipient}")
    print(f"In Stock Only : {intent.in_stock_only}")
    print(f"Min Rating : {intent.min_rating}")
    print(f"Brand : {intent.brand}")