"""Discourse forum scraper using the public JSON API."""

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from config import DATA_DIR, FORUMS, REQUEST_DELAY, HIGH_SIGNAL_MIN_REPLIES, HIGH_SIGNAL_MIN_VIEWS


def fetch_json(url: str, retries: int = 2) -> dict | None:
    """Fetch JSON from a URL with retries."""
    headers = {"Accept": "application/json"}
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 10))
                print(f"  Rate limited, waiting {wait}s...")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            if attempt < retries:
                time.sleep(2)
            else:
                print(f"  Failed to fetch {url}: {e}")
                return None
    return None


def scrape_forum(protocol: str, days: int = 7) -> list[dict]:
    """
    Scrape recent governance topics from a protocol's Discourse forum.

    Returns a list of topic dicts with metadata and (for high-signal topics)
    full post content.
    """
    forum = FORUMS[protocol]
    base_url = forum["base_url"].rstrip("/")
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    category_ids = {c["id"] for c in forum["categories"]}

    print(f"\n[{protocol}] Scraping {base_url} (last {days} days)")

    # Fetch latest topics (paginated)
    all_topics = []
    page = 0
    while True:
        url = f"{base_url}/latest.json?page={page}"
        data = fetch_json(url)
        time.sleep(REQUEST_DELAY)

        if not data or "topic_list" not in data:
            break

        topics = data["topic_list"].get("topics", [])
        if not topics:
            break

        # Discourse sorts by bumped_at, not created_at. Topics bumped
        # recently but created long ago appear early. Use bumped_at for
        # the stop condition, and include topics where either created_at
        # or last_posted_at is within our window.
        all_old = True
        for t in topics:
            if t.get("pinned"):
                continue

            # Check if this topic has any recent activity
            bumped = t.get("bumped_at") or t.get("created_at")
            bumped_dt = datetime.fromisoformat(bumped.replace("Z", "+00:00"))
            created_dt = datetime.fromisoformat(t["created_at"].replace("Z", "+00:00"))
            last_posted = t.get("last_posted_at") or t["created_at"]
            last_posted_dt = datetime.fromisoformat(last_posted.replace("Z", "+00:00"))

            if bumped_dt >= cutoff:
                all_old = False

            # Include if created or last posted within our window
            if created_dt < cutoff and last_posted_dt < cutoff:
                continue

            if t.get("category_id") in category_ids:
                all_topics.append({
                    "id": t["id"],
                    "title": t["title"],
                    "slug": t.get("slug", ""),
                    "created_at": t["created_at"],
                    "last_posted_at": last_posted,
                    "category_id": t.get("category_id"),
                    "reply_count": t.get("reply_count", 0),
                    "views": t.get("views", 0),
                    "like_count": t.get("like_count", 0),
                    "url": f"{base_url}/t/{t.get('slug', '')}/{t['id']}",
                })

        # Stop paginating only when ALL topics on the page are old
        if all_old:
            break
        page += 1
        if page > 10:  # safety limit
            break

    print(f"  Found {len(all_topics)} topics in governance categories")

    # Fetch full posts for high-signal topics
    high_signal = [
        t for t in all_topics
        if t["reply_count"] >= HIGH_SIGNAL_MIN_REPLIES
        or t["views"] >= HIGH_SIGNAL_MIN_VIEWS
    ]
    # Also include the most recent topics even if low-signal (up to 5)
    low_signal_recent = [t for t in all_topics if t not in high_signal][:5]
    to_fetch = high_signal + low_signal_recent

    print(f"  Fetching full posts for {len(to_fetch)} high-signal/recent topics")

    for topic in to_fetch:
        url = f"{base_url}/t/{topic['id']}.json"
        data = fetch_json(url)
        time.sleep(REQUEST_DELAY)

        if data and "post_stream" in data:
            posts = data["post_stream"].get("posts", [])
            # Get first post (OP) + up to 10 most-liked replies
            op = posts[0] if posts else None
            replies = sorted(posts[1:], key=lambda p: p.get("like_count", 0), reverse=True)[:10]
            relevant_posts = ([op] if op else []) + replies

            topic["posts"] = [
                {
                    "username": p.get("username", ""),
                    "content": p.get("cooked", ""),  # HTML content
                    "like_count": p.get("like_count", 0),
                    "created_at": p.get("created_at", ""),
                }
                for p in relevant_posts
            ]

    # Cache raw data
    cache_dir = DATA_DIR / protocol.lower().replace(" ", "_").replace("(", "").replace(")", "")
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"topics_{datetime.now().strftime('%Y%m%d')}.json"
    with open(cache_file, "w") as f:
        json.dump(all_topics, f, indent=2)
    print(f"  Cached to {cache_file}")

    return all_topics


def scrape_all(days: int = 7) -> dict[str, list[dict]]:
    """Scrape all configured forums."""
    results = {}
    for protocol in FORUMS:
        results[protocol] = scrape_forum(protocol, days)
    return results
