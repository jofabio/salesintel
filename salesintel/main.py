from contextlib import asynccontextmanager, closing
from datetime import date
from io import StringIO
import csv

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from .db import ROOT, START, END, connect, initialize
from .analytics import Filters, dashboard, detail_rows


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="SalesIntel API", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/filters")
def options():
    with closing(connect()) as conn:
        return {
            "regions": [r[0] for r in conn.execute("SELECT DISTINCT region FROM sales ORDER BY region")],
            "categories": [r[0] for r in conn.execute("SELECT DISTINCT category FROM products ORDER BY category")],
            "channels": [r[0] for r in conn.execute("SELECT DISTINCT channel FROM sales ORDER BY channel")],
            "start": START, "end": END,
        }


def validate(start, end, region, category, channel):
    try:
        return Filters(start, end, region, category, channel)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/dashboard")
def summary(start: date = date(2025,1,1), end: date = END, region: str = "", category: str = "", channel: str = ""):
    with closing(connect()) as conn:
        return dashboard(conn, validate(start, end, region, category, channel))


@app.get("/api/export")
def export(start: date = date(2025,1,1), end: date = END, region: str = "", category: str = "", channel: str = ""):
    buffer = StringIO()
    writer = csv.writer(buffer)
    with closing(connect()) as conn:
        cursor = detail_rows(conn, validate(start, end, region, category, channel))
        writer.writerow([column[0] for column in cursor.description])
        writer.writerows(cursor)
    return Response(buffer.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="salesintel-vendas.csv"'})
