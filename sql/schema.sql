PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents > 0),
    cost_cents INTEGER NOT NULL CHECK (cost_cents >= 0 AND cost_cents <= price_cents)
);
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    sold_on TEXT NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products(id),
    region TEXT NOT NULL,
    channel TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    gross_cents INTEGER NOT NULL,
    discount_cents INTEGER NOT NULL,
    cost_cents INTEGER NOT NULL,
    CHECK (gross_cents >= discount_cents AND discount_cents >= 0),
    CHECK (cost_cents >= 0)
);
CREATE INDEX IF NOT EXISTS ix_sales_date ON sales(sold_on);
CREATE INDEX IF NOT EXISTS ix_sales_product ON sales(product_id);
CREATE INDEX IF NOT EXISTS ix_sales_region_channel ON sales(region, channel);
