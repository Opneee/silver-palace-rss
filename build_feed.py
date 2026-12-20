#!/usr/bin/env python3
"""Build an RSS feed from Silver Palace's official English news API."""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import requests

BASE = "https://silverpalace.elementagames.com"
API = BASE + "/server/index.php/home/news_list"
LISTING = BASE + "/en-us/news"
DETAIL = BASE + "/en-us/newsDetail?id={}"
OUT = "feed.xml"
PAGE_SIZE = 50
MAX_ITEMS = 200
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SilverPalaceRSS/1.0; +https://github.com/Opneee/silver-palace-rss)",
    "Accept": "application/json",
}


def published_at(post: dict) -> dt.datetime:
    """Prefer the API's exact Unix timestamp, falling back to its date field."""
    timestamp = post.get("show_time")
    if timestamp:
        try:
            return dt.datetime.fromtimestamp(int(timestamp), tz=dt.timezone.utc)
        except (TypeError, ValueError, OverflowError):
            pass

    date = str(post.get("publish_date") or "")
    try:
        return dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        raise ValueError(f"Article {post.get('id')} has no usable publication date")


def fetch_posts() -> list[dict]:
    session = requests.Session()
    session.headers.update(HEADERS)
    posts: dict[str, dict] = {}
    page = 1
    total_pages = 1

    while page <= total_pages and len(posts) < MAX_ITEMS:
        response = session.get(
            API,
            params={"lang": "en-us", "page": page, "size": PAGE_SIZE},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()

        if payload.get("code") != 0:
            raise RuntimeError(
                f"Silver Palace API returned code {payload.get('code')}: "
                f"{payload.get('desc', 'unknown error')}"
            )

        data = payload.get("data") or {}
        article_list = data.get("list") or []
        if not isinstance(article_list, list):
            raise RuntimeError("Silver Palace API returned an invalid article list")

        for article in article_list:
            category = str(article.get("category") or "").lower()
            # The official API calls notices "announcements"; events are excluded.
            if category not in ("news", "announcements"):
                continue
            if article.get("is_draft") == 1:
                continue

            article_id = str(article.get("id") or "").strip()
            title = html.unescape(str(article.get("title") or "")).strip()
            if not article_id or not title:
                continue

            image = str(article.get("banner_img") or article.get("cover") or "").strip()
            description = html.unescape(str(article.get("desc") or "")).strip()
            posts[article_id] = {
                "id": article_id,
                "title": title,
                "link": DETAIL.format(article_id),
                "image": image,
                "description": description,
                "pubdate": published_at(article),
                "category": "News" if category == "news" else "Notices",
            }

        try:
            total_pages = max(1, int(data.get("total_page") or page))
        except (TypeError, ValueError):
            total_pages = page

        print(
            f"Fetched page {page}/{total_pages}: "
            f"{len(article_list)} API items, {len(posts)} News/Notices collected"
        )
        page += 1

        if not article_list:
            break

    if not posts:
        raise RuntimeError(
            "The official API returned no News or Notices; refusing to publish an empty feed."
        )

    return sorted(posts.values(), key=lambda item: item["pubdate"], reverse=True)[:MAX_ITEMS]


def main() -> None:
    items = fetch_posts()
    now = email.utils.format_datetime(dt.datetime.now(dt.timezone.utc), usegmt=True)
    chunks = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">',
        "<channel>",
        "<title>Silver Palace — Official News &amp; Notices</title>",
        f"<link>{html.escape(LISTING)}</link>",
        "<description>Official Silver Palace news and notices from Elementa Games.</description>",
        "<language>en-us</language>",
        f"<lastBuildDate>{now}</lastBuildDate>",
    ]

    for post in items:
        esc = lambda value: html.escape(str(value or ""), quote=False)
        chunks.extend([
            "<item>",
            f"<title>{esc(post['title'])}</title>",
            f"<link>{esc(post['link'])}</link>",
            f"<guid isPermaLink=\"true\">{esc(post['link'])}</guid>",
            f"<category>{esc(post['category'])}</category>",
            f"<description>{esc(post['description'])}</description>",
            f"<pubDate>{email.utils.format_datetime(post['pubdate'], usegmt=True)}</pubDate>",
        ])
        if post["image"]:
            image_url = html.escape(post["image"], quote=True)
            chunks.append(f'<media:content url="{image_url}" medium="image" />')
            chunks.append(f'<media:thumbnail url="{image_url}" />')
        chunks.append("</item>")

    chunks.extend(["</channel>", "</rss>"])
    with open(OUT, "w", encoding="utf-8") as feed:
        feed.write("\n".join(chunks) + "\n")
    print(f"Wrote {len(items)} official News/Notices items to {OUT}")


if __name__ == "__main__":
    main()
