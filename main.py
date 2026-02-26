import os, json
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy.exc import IntegrityError

from storage import get_session, Item
from ingest import fetch_rss_items
from scoring import RelevanceScorer
from notify import notify_slack, notify_teams, notify_email

# ✅ add this import
from tagging import find_companies

load_dotenv()

def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)

def format_alert(watch_name: str, item, confidence: float, reason: str) -> str:
    return (
        f"🧠 Trend Alert ({watch_name})\n"
        f"Confidence: {confidence:.2f}\n"
        f"Title: {item['title']}\n"
        f"Link: {item['link']}\n"
        f"Why: {reason}\n"
        f"Source: {item['source']}"
    )

def poll_once():
    cfg = load_config()

    # ✅ add Google News feeds at runtime
    from feeds import google_news_rss

    db_url = os.getenv("DB_URL", "sqlite:///trendbot.db")
    session = get_session(db_url)
    scorer = RelevanceScorer()

    feeds = list(cfg.get("rss_feeds", []))

    # Add Google News RSS feeds for each company
    companies_master = cfg.get("companies_master", [])
    for c in companies_master:
        feeds.append(google_news_rss(c))

    watchlists = cfg.get("watchlists", [])
    threshold = float(cfg.get("thresholds", {}).get("alert_confidence", 0.72))

    inserted_rows = []
    for feed in feeds:
        for it in fetch_rss_items(feed_url=feed, limit=25):
            # ✅ compute company matches on insert
            text_for_match = f"{it['title']} {it.get('summary','')}"
            matched = find_companies(text_for_match, companies_master)

            row = Item(
                source=it["source"],
                title=it["title"],
                link=it["link"],
                published=it.get("published"),
                summary=it.get("summary"),
                watchlist="__unscored__",
                companies=",".join(matched) if matched else ""
            )
            try:
                session.add(row)
                session.commit()
                session.refresh(row)
                inserted_rows.append((row.id, it))
            except IntegrityError:
                session.rollback()

    if not inserted_rows:
        print("No new items.")
        return

    # Score each new item per watchlist
    for item_id, it in inserted_rows:
        best = (0.0, None, None)  # (conf, watch_name, reason)

        for watch in watchlists:
            conf, reason = scorer.score(it, watch)
            if conf > best[0]:
                best = (conf, watch["name"], reason)

        conf, watch_name, reason = best

        # update DB with best score
        db_item = session.get(Item, item_id)
        db_item.confidence = conf
        db_item.watchlist = watch_name or "__unscored__"
        db_item.reason = reason
        session.commit()

        # send alert if above threshold
        if conf >= threshold:
            text = format_alert(watch_name, it, conf, reason)
            notify_slack(text)
            notify_teams(text)
            notify_email(subject=f"Trend Alert: {watch_name} ({conf:.2f})", body=text)

    print(f"Processed {len(inserted_rows)} new items.")

def main():
    # poll every 5 minutes (MVP)
    sched = BlockingScheduler()
    sched.add_job(poll_once, "interval", minutes=5, max_instances=1, coalesce=True)
    print("Trend Alert Bot running. Polling every 5 minutes...")
    poll_once()
    sched.start()

if __name__ == "__main__":
    main()
