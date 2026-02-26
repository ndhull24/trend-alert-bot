import feedparser
from datetime import datetime
from typing import List, Dict, Any
from bs4 import BeautifulSoup
import html

def _parse_dt(entry) -> datetime | None:
    if getattr(entry, "published_parsed", None):
        return datetime(*entry.published_parsed[:6])
    return None

def clean_html(text: str) -> str:
    if not text:
        return ""
    # decode HTML entities (&amp; &#32; etc.)
    text = html.unescape(text)
    # strip tags safely
    soup = BeautifulSoup(text, "lxml")
    cleaned = soup.get_text(separator=" ", strip=True)
    # collapse extra whitespace
    return " ".join(cleaned.split())

def fetch_rss_items(feed_url: str, limit: int = 25) -> List[Dict[str, Any]]:
    fp = feedparser.parse(feed_url)
    out = []
    for e in fp.entries[:limit]:
        raw_summary = (getattr(e, "summary", "") or "").strip()
        out.append({
            "source": feed_url,
            "title": (getattr(e, "title", "") or "").strip(),
            "link": (getattr(e, "link", "") or "").strip(),
            "published": _parse_dt(e),
            "summary": clean_html(raw_summary),   # ✅ cleaned
            "raw_summary": raw_summary            # optional for debugging
        })
    return [x for x in out if x["title"] and x["link"]]
