from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
import os

from dotenv import load_dotenv
import json

load_dotenv()

from storage import Base, Item 

DB_URL = os.getenv("DB_URL", "sqlite:///trendbot.db")

engine = create_engine(DB_URL, future=True)

# ✅ Ensure tables exist
Base.metadata.create_all(engine)


templates = Jinja2Templates(directory="web/templates")

app = FastAPI(title="Competitive News & Trend Alert Bot")


def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request, watchlist: str = "All", company: str = "All", alerts_only: bool = False
):
    cfg = load_config()

    # Build dropdown options from config
    watchlists = ["All"] + [w["name"] for w in cfg.get("watchlists", [])]

    # Use companies_master directly for dropdown options
    companies = ["All"] + cfg.get("companies_master", [])

    with Session(bind=engine) as session:
        stmt = select(Item).order_by(Item.created_at.desc()).limit(400)
        items = session.execute(stmt).scalars().all()

    # Filters
    if alerts_only:
        items = [i for i in items if (i.confidence is not None and i.confidence >= 0.72)]

    if watchlist != "All":
        items = [i for i in items if i.watchlist == watchlist]

    # Filter using DB-tagged companies field (comma-separated)
    if company != "All":
        c = company.strip()
        items = [i for i in items if i.companies and c in (i.companies.split(","))]

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "items": items,
            "alerts_only": alerts_only,
            "watchlists": watchlists,
            "companies": companies,
            "selected_watchlist": watchlist,
            "selected_company": company,
        },
    )
