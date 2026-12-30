from dataclasses import dataclass
from datetime import date
from statistics import mean
import sqlite3

@dataclass(frozen=True)
class Filters:
    start: date
    end: date
    region: str = ""
    category: str = ""
    channel: str = ""

    def __post_init__(self):
        if self.start > self.end:
            raise ValueError("Data inicial deve ser anterior ou igual à final.")

    def clause(self):
        parts = ["s.sold_on BETWEEN ? AND ?"]
        values = [self.start.isoformat(), self.end.isoformat()]
        for field, value in (("s.region", self.region), ("p.category", self.category), ("s.channel", self.channel)):
            if value:
                parts.append(f"{field} = ?")
                values.append(value)
        return " AND ".join(parts), values


BASE = " FROM sales s JOIN products p ON p.id = s.product_id WHERE "
METRICS = """COUNT(*) AS orders, COALESCE(SUM(s.quantity),0) AS units,
 COALESCE(SUM(s.gross_cents-s.discount_cents),0) AS revenue,
 COALESCE(SUM(s.gross_cents-s.discount_cents-s.cost_cents),0) AS profit,
 COALESCE(SUM(s.discount_cents),0) AS discount"""


def money(row):
    result = dict(row)
    for key in ("revenue", "profit", "discount"):
        if key in result:
            result[key] = round(result[key] / 100, 2)
    return result


def dashboard(conn: sqlite3.Connection, filters: Filters):
    clause, values = filters.clause()
    def query(sql):
        return conn.execute(sql, values).fetchall()
    totals = money(query("SELECT " + METRICS + BASE + clause)[0])
    totals["margin"] = round(100 * totals["profit"] / totals["revenue"], 2) if totals["revenue"] else 0
    totals["ticket"] = round(totals["revenue"] / totals["orders"], 2) if totals["orders"] else 0
    monthly = [money(r) for r in query("SELECT substr(s.sold_on,1,7) AS label, " + METRICS + BASE + clause + " GROUP BY label ORDER BY label")]
    def group(field):
        return [money(r) for r in query("SELECT " + field + " AS label, " + METRICS + BASE + clause + " GROUP BY label ORDER BY revenue DESC, label")]
    products = [money(r) for r in query("SELECT p.name AS label,p.category, " + METRICS + BASE + clause + " GROUP BY p.id ORDER BY revenue DESC, label")]
    return {"totals": totals, "monthly": monthly, "regions": group("s.region"),
            "categories": group("p.category"), "channels": group("s.channel"),
            "products": products, "forecast": forecast(monthly, filters)}


def forecast(monthly, filters):
    """Baseline: mean of the latest three complete calendar months in the selected window."""
    import calendar
    complete = [row for row in monthly
                if date.fromisoformat(row["label"] + "-01") >= filters.start
                and date.fromisoformat(row["label"] + "-" + str(calendar.monthrange(*map(int, row["label"].split("-")))[1])) <= filters.end]
    if len(complete) < 3:
        return {"points": [], "method": "São necessários pelo menos três meses completos.", "months_used": []}
    recent = complete[-3:]
    year, month = map(int, recent[-1]["label"].split("-"))
    value = round(mean(row["revenue"] for row in recent), 2)
    points = []
    for _ in range(3):
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        points.append({"label": f"{year:04d}-{month:02d}", "revenue": value})
    return {"points": points, "method": "Média móvel de 3 meses completos; baseline indicativo, sem garantia.", "months_used": [r["label"] for r in recent]}


def detail_rows(conn, filters):
    clause, values = filters.clause()
    return conn.execute("""SELECT s.id,s.sold_on,p.name AS product,p.category,s.region,s.channel,s.quantity,
         s.gross_cents/100.0 AS gross_brl,s.discount_cents/100.0 AS discount_brl,
         (s.gross_cents-s.discount_cents)/100.0 AS revenue_brl,
         s.cost_cents/100.0 AS cost_brl,(s.gross_cents-s.discount_cents-s.cost_cents)/100.0 AS gross_profit_brl"""
         + BASE + clause + " ORDER BY s.sold_on,s.id", values)
