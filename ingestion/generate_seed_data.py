"""Generate deterministic sample source data (customers, products, orders).

Writes three CSV files to the ``data/source/`` directory next to the project
root. The data is synthetic but realistic: a small retail business with
customers, a product catalogue and roughly two years of order history.

The script uses only the Python standard library, so it runs anywhere:

    python ingestion/generate_seed_data.py
    python ingestion/generate_seed_data.py --orders 20000 --seed 7
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_ROOT / "data" / "source"

FIRST_NAMES = [
    "Ava", "Liam", "Maya", "Noah", "Zoe", "Omar", "Lena", "Ezra", "Nina",
    "Caleb", "Iris", "Jonas", "Priya", "Marco", "Tara", "Felix", "Ruth",
    "Hassan", "Elif", "Victor", "Nadia", "Simon", "Aisha", "Peter", "Lena",
    "Karim", "Julia", "Owen", "Sana", "Diego", "Mira", "Tom", "Anika",
    "Yusuf", "Clara", "Ravi", "Elena", "Marcus", "Lily", "Oscar", "Farah",
]
LAST_NAMES = [
    "Islam", "Rahman", "Smith", "Johnson", "Khan", "Garcia", "Muller",
    "Brown", "Ali", "Novak", "Kim", "Haddad", "Fischer", "Ahmed", "Rossi",
    "Dubois", "Nagy", "Silva", "Kowalski", "Demir", "Larsen", "Costa",
    "Weber", "Aziz", "Frost", "Malik", "Santos", "Berg", "Osei", "Lindh",
]
CITIES = [
    ("Dhaka", "BD"), ("Chattogram", "BD"), ("Baltimore", "US"),
    ("New York", "US"), ("Toronto", "CA"), ("London", "GB"),
    ("Berlin", "DE"), ("Dubai", "AE"), ("Singapore", "SG"), ("Sydney", "AU"),
]
SEGMENTS = ["consumer", "small_business", "enterprise"]

PRODUCTS = [
    # (name, category, base price USD)
    ("Wireless Mouse", "Accessories", 24.99),
    ("Mechanical Keyboard", "Accessories", 79.50),
    ("USB-C Hub", "Accessories", 45.00),
    ("Laptop Stand", "Accessories", 39.99),
    ("27in Monitor", "Displays", 219.99),
    ("24in Monitor", "Displays", 149.99),
    ("Ultrabook 14", "Computers", 899.00),
    ("Workstation 16", "Computers", 1599.00),
    ("Tablet 11in", "Computers", 329.00),
    ("Noise-Cancel Headphones", "Audio", 129.99),
    ("Bluetooth Speaker", "Audio", 59.99),
    ("Webcam HD", "Accessories", 69.00),
    ("Ergonomic Chair", "Furniture", 249.00),
    ("Standing Desk", "Furniture", 499.00),
    ("Desk Lamp", "Furniture", 34.50),
    ("External SSD 1TB", "Storage", 109.99),
    ("External HDD 4TB", "Storage", 94.99),
    ("NAS Drive Bay", "Storage", 289.00),
    ("Wi-Fi Router", "Networking", 119.00),
    ("Mesh Wi-Fi 3-Pack", "Networking", 229.00),
    ("Network Switch 8-Port", "Networking", 54.99),
    ("Smartphone Case", "Accessories", 19.99),
    ("Power Bank 20000mAh", "Accessories", 39.00),
    ("USB-C Cable 2m", "Accessories", 12.99),
    ("Docking Station", "Accessories", 179.00),
    ("Graphics Tablet", "Computers", 199.00),
    ("Laser Printer", "Office", 189.99),
    ("Document Scanner", "Office", 259.00),
    ("Office Shredder", "Office", 89.99),
    ("Whiteboard 120cm", "Office", 74.50),
]

ORDER_STATUSES = ["completed", "completed", "completed", "completed",
                  "shipped", "shipped", "pending", "cancelled", "returned"]
CHANNELS = ["online", "retail_store", "partner"]


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"wrote {len(rows):>7,} rows -> {path.relative_to(PROJECT_ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=250)
    parser.add_argument("--orders", type=int, default=6000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)

    # --- customers -------------------------------------------------------
    customers = []
    used_emails: set[str] = set()
    for i in range(1, args.customers + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        email = f"{first.lower()}.{last.lower()}{i}@example.com"
        assert email not in used_emails
        used_emails.add(email)
        city, country = rng.choice(CITIES)
        signup = date(2022, 1, 1) + timedelta(days=rng.randint(0, 900))
        customers.append([
            i, first, last, email, city, country,
            rng.choice(SEGMENTS), signup.isoformat(),
        ])

    # --- products --------------------------------------------------------
    products = [
        [idx, name, category, price]
        for idx, (name, category, price) in enumerate(PRODUCTS, start=1)
    ]

    # --- orders ----------------------------------------------------------
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    span_days = (end - start).days
    orders = []
    for order_id in range(1, args.orders + 1):
        product_id = rng.randint(1, len(PRODUCTS))
        base_price = PRODUCTS[product_id - 1][2]
        # small price drift per order, rounded to cents
        unit_price = round(base_price * rng.uniform(0.9, 1.1), 2)
        order_date = start + timedelta(days=rng.randint(0, span_days))
        orders.append([
            order_id,
            rng.randint(1, args.customers),
            product_id,
            order_date.isoformat(),
            rng.randint(1, 5),          # quantity
            unit_price,
            rng.choice(ORDER_STATUSES),
            rng.choice(CHANNELS),
        ])
    orders.sort(key=lambda r: r[3])  # chronological, like a real extract

    write_csv(SOURCE_DIR / "customers.csv",
              ["customer_id", "first_name", "last_name", "email", "city",
               "country", "segment", "signup_date"], customers)
    write_csv(SOURCE_DIR / "products.csv",
              ["product_id", "product_name", "category", "list_price"],
              products)
    write_csv(SOURCE_DIR / "orders.csv",
              ["order_id", "customer_id", "product_id", "order_date",
               "quantity", "unit_price", "status", "channel"], orders)


if __name__ == "__main__":
    main()
