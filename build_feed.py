#!/usr/bin/env python3
"""Build an RSS feed from Silver Palace's official English news listing."""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://silverpalace.elementagames.com"
LISTING = BASE + "/en-us/news"
OUT = "feed.xml"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SilverPalaceRSS/1.0; +https://github.com/Opneee/silver-palace-rss)"
}
DETAIL_RE = re.compile(r"(?:^|/)(?:news|newsDetail)/?\?id=(\d+)", re.I)
DATE_RE = re.compile(r"\b(20\d{2})[./年-](\d{1,2})[./月-](\d{1,2})")


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def parse_date(value: str):
    match = DATE_RE.search(value)
    if not match:
        return None
    try:
        return dt.datetime(
            int(match.group(1)), int(match.group(2)), int(match.group(3)),
            tzinfo=dt.timezone.utc,
        )
    except ValueError:
        return None


def main() -> None:
    response = requests.get(LISTING, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    posts = {}
    for anchor in soup.select('a[href*="newsDetail"]'):
        href = anchor.get("href", "")
        match = DETAIL_RE.search(href)
        if not match:
            continue

        # Find the smallest enclosing card that contains both a category and
        # a publish date. This avoids matching a category label from the page
        # navigation or a neighbouring article.
        card = anchor
        card_text = ""
        category = ""
        published = None
        for parent in anchor.parents:
            if getattr(parent, "name", None) in ("body", "html"):
                break
            candidate_text = clean(parent.get_text(" ", strip=True))
            candidate_category = re.search(
                r"(?<![A-Za-z])(News|Notices|Events)(?![A-Za-z])",
                candidate_text,
                re.I,
            )
            candidate_date = parse_date(candidate_text)
            if candidate_category and candidate_date:
                card = parent
                card_text = candidate_text
                category = candidate_category.group(1).lower()
                published = candidate_date
                break

        # The official listing has News, Notices and Events tabs. Only include
        # News and Notices; do not infer category from article body text.
        if category not in ("news", "notices"):
            continue

        heading = card.find(["h1", "h2", "h3", "h4"])
        title = clean(heading.get_text(" ", strip=True)) if heading else ""
        if not title:
            title = clean(anchor.get_text(" ", strip=True))
        if not title:
            continue

        image = ""
        img = card.find("img")
        if img:
            image = urljoin(
                BASE,
                img.get("src") or img.get("data-src") or img.get("data-original") or "",
            )

        normalized_href = href if href.startswith("/") else "/en-us/" + href.lstrip("/")
        link = urljoin(BASE, normalized_href)
        posts[match.group(1)] = {
            "title": title,
            "link": link,
            "image": image,
            "description": card_text[:1200],
            "pubdate": published,
            "category": category,
        }

    if not posts:
        raise RuntimeError(
            "No News or Notices articles were parsed from the official listing. "
            "The site may have changed its markup; refusing to publish an empty feed."
        )

    items = sorted(posts.values(), key=lambda p: p["pubdate"], reverse=True)[:100]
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
        esc = lambda value: html.escape(value or "", quote=False)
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
            chunks.append(
                f'<media:content url="{image_url}" medium="image" />'
            )
            chunks.append(
                f'<media:thumbnail url="{image_url}" />'
            )
        chunks.append("</item>")

    chunks.extend(["</channel>", "</rss>"])
    with open(OUT, "w", encoding="utf-8") as feed:
        feed.write("\n".join(chunks) + "\n")
    print(f"Wrote {len(items)} official News/Notices items to {OUT}")


if __name__ == "__main__":
    main()
