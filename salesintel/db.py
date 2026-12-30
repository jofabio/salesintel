from pathlib import Path
import os
import random
import sqlite3
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("SALESINTEL_DB", ROOT / "data" / "sales.db"))
PRODUCTS = [
    ("Notebook Pro", "Tecnologia", 329900, 235000),
    ("Monitor 27", "Tecnologia", 129900, 78000),
    ("Teclado mecânico", "Tecnologia", 32900, 16000),
    ("Headset sem fio", "Tecnologia", 26900, 13000),
    ("Cadeira ergonômica", "Escritório", 89900, 47000),
    ("Mesa compacta", "Escritório", 64900, 35500),
    ("Suporte de notebook", "Escritório", 11900, 4700),
    ("Luminária LED", "Escritório", 14900, 6500),
    ("Mochila urbana", "Acessórios", 21900, 9200),
    ("Hub USB-C", "Acessórios", 19900, 8200),
    ("Cabo USB-C", "Acessórios", 4900, 1700),
    ("Mouse sem fio", "Acessórios", 8900, 3600),
]
REGIONS = ("Nordeste", "Sudeste", "Sul", "Centro-Oeste", "Norte")
CHANNELS = ("E-commerce", "Loja física", "Marketplace")
START, END = date(2024, 1, 1), date(2025, 12, 31)


def connect(path=DB_PATH):
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize(path=DB_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]:
            return
        conn.executemany("INSERT INTO products(name, category, price_cents, cost_cents) VALUES (?, ?, ?, ?)", PRODUCTS)
        rng = random.Random(42)
        rows = []
        for day in range((END - START).days + 1):
            current = START + timedelta(days=day)
            seasonal = 1.45 if current.month in (11, 12) else 0.8 if current.month in (1, 2) else 1.0
            demand = int(rng.randint(5, 12) * seasonal * (1.18 if current.year == 2025 else 1))
            for _ in range(demand):
                i = rng.choices(range(len(PRODUCTS)), weights=[3, 5, 8, 9, 4, 4, 9, 8, 12, 14, 18, 15])[0]
                _, _, price, cost = PRODUCTS[i]
                qty = rng.choices([1, 2, 3, 4], weights=[76, 16, 6, 2])[0]
                gross = price * qty
                discount = gross * rng.choices([0, 5, 10, 15], weights=[48, 24, 20, 8])[0] // 100
                region = rng.choices(REGIONS, weights=[28, 37, 17, 10, 8])[0]
                channel = rng.choices(CHANNELS, weights=[49, 31, 20])[0]
                rows.append((current.isoformat(), i + 1, region, channel, qty, gross, discount, cost * qty))
        conn.executemany("""INSERT INTO sales(sold_on, product_id, region, channel, quantity,
                            gross_cents, discount_cents, cost_cents) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", rows)
