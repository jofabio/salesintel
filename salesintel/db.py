from pathlib import Path
import os
import random
import sqlite3
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("SALESINTEL_DB", ROOT / "data" / "sales_v2.db"))
PRODUCTS = [
    ("Tablet 11", "Tecnologia", 189900, 121000),
    ("Monitor ultrawide", "Tecnologia", 159900, 97000),
    ("Teclado compacto", "Tecnologia", 24900, 12300),
    ("Microfone USB", "Tecnologia", 36900, 18900),
    ("Cadeira executiva", "Escritório", 109900, 67000),
    ("Mesa ajustável", "Escritório", 119900, 71000),
    ("Organizador de cabos", "Escritório", 6900, 2900),
    ("Luminária de mesa", "Escritório", 17900, 8500),
    ("Case para tablet", "Acessórios", 13900, 6100),
    ("Carregador portátil", "Acessórios", 22900, 11500),
    ("Cabo HDMI", "Acessórios", 6900, 2800),
    ("Mouse vertical", "Acessórios", 15900, 7300),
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
        rng = random.Random(217)
        rows = []
        for day in range((END - START).days + 1):
            current = START + timedelta(days=day)
            seasonal = 1.32 if current.month in (11, 12) else 0.87 if current.month in (1, 2) else 1.0
            demand = int(rng.randint(7, 14) * seasonal * (1.12 if current.year == 2025 else 1))
            for _ in range(demand):
                i = rng.choices(range(len(PRODUCTS)), weights=[6, 5, 10, 7, 4, 3, 14, 8, 12, 11, 16, 14])[0]
                _, _, price, cost = PRODUCTS[i]
                qty = rng.choices([1, 2, 3, 4], weights=[76, 16, 6, 2])[0]
                gross = price * qty
                discount = gross * rng.choices([0, 5, 10, 15], weights=[48, 24, 20, 8])[0] // 100
                region = rng.choices(REGIONS, weights=[33, 29, 19, 11, 8])[0]
                channel = rng.choices(CHANNELS, weights=[42, 34, 24])[0]
                rows.append((current.isoformat(), i + 1, region, channel, qty, gross, discount, cost * qty))
        conn.executemany("""INSERT INTO sales(sold_on, product_id, region, channel, quantity,
                            gross_cents, discount_cents, cost_cents) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", rows)
