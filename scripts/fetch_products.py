import urllib.request
import json
import os

BASE_URL = "https://dummyjson.com/products"
LIMIT = 30
output_dir = "dataset"
output_file = os.path.join(output_dir, "products.json")

os.makedirs(output_dir, exist_ok=True)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode())

# Get first page to find total count
first_page = fetch(f"{BASE_URL}?limit={LIMIT}&skip=0")
total = first_page["total"]
all_products = first_page["products"]

print(f"Total products: {total}")
print(f"Fetched page 1 ({len(all_products)} products)")

skip = LIMIT
page = 2
while skip < total:
    data = fetch(f"{BASE_URL}?limit={LIMIT}&skip={skip}")
    all_products.extend(data["products"])
    print(f"Fetched page {page} ({len(data['products'])} products)")
    skip += LIMIT
    page += 1

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(all_products, f, indent=2, ensure_ascii=False)

print(f"\nDone. Saved {len(all_products)} products to {output_file}")
