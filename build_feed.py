#!/usr/bin/env python3
"""Build an RSS feed from Silver Palace's official English news listing."""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import re
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://silverpalace.elementagames.com"
LISTING = BASE + "/en-us/news"
OUT = "feed.xml"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SilverPalaceRSS/1.0; +https://github.com/Opneee/silver-palace-rss)"
}
DETAIL_RE = re.compile(r"/en-us/newsDetail\?id=(\d+)", re.I)
DATE_RE = re.compile(r"\b(20\d{2})[./年-](\d{1,2})[./月-](\d{1,2})")


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def main() -> None:
    response = requests.get(LISTING, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    posts = {}
    for a in soup.select('a[href*="newsDetail"]'):
        href = a.get("href", "")
        match = DETAIL_RE.search(href)
        if not match:
            continue
        post_id = match.group(1)
        card = a
        for _ in range(5):
            if card.parent:
                card = card.parent
            text = clean(card.get_text(" ", strip=True))
            if len(text) > 35:
                break
        card_text = clean(card.get_text(" ", strip=True))
        # The listing can include multiple content categories. Keep News and
        # Notices, and deliberately omit cards explicitly labelled as Events.
        if re.search(r"\bevents?\b", card_text, re.I):
            continue

        title = clean(a.get_text(" ", strip=True))
        if not title or len(title) < 3:
            heading = card.find(["h1", "h2", "h3", "h4"])
            title = clean(heading.get_text(" ", strip=True)) if heading else ""
        if not title:
            continue

        link = urljoin(BASE, href)
        image = ""
        img = card.find("img")
        if img:
            image = urljoin(BASE, img.get("src") or img.get("data-src") or "")
        date_match = DATE_RE.search(card_text)
        pubdate = None
        if date_match:
            try:
                pubdate = dt.datetime(
                    int(date_match.group(1)), int(date_match.group(2)),
                    int(date_match.group(3)), tzinfo=dt.timezone.utc
                )
            except ValueError:
                pass

        posts[post_id] = {
            "title": title,
            "link": link,
            "image": image,
            "description": card_text[:1200],
            "pubdate": pubdate,
        }

    if not posts:
        raise RuntimeError(
            "No official announcement links were found on the news listing. "
            "The website may have changed its page structure; refusing to publish an empty feed."
        )

    items = sorted(
        posts.values(),
        key=lambda p: p["pubdate"] or dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc),
        reverse=True,
    )[:50]

    now = email.utils.format_datetime(dt.datetime.now(dt.timezone.utc), usegmt=True)
    chunks = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:media="http://search.yahoo.com/mrss/">',
        '<channel>',
        '<title>Silver Palace — Official News &amp; Notices</title>',
        '<link>' + LISTING + '</link>',
        '<description>Official Silver Palace news and notices from Elementa Games.</description>',
        '<language>en-us</language>',
        '<lastBuildDate>' + now + '</lastBuildDate>',
    ]
    for p in items:
        esc = lambda s: html.escape(s or "", quote=False)
        chunks += [
            '<item>',
            '<title>' + esc(p["title"]) + '</title>',
            '<link>' + esc(p["link"]) + '</link>',
            '<guid isPermaLink="true">' + esc(p["link"]) + '</guid>',
            '<description>' + esc(p["description"]) + '</description>',
        ]
        if p["pubdate"]:
            chunks.append('<pubDate>' + email.utils.format_datetime(p["pubdate"], usegmt=True) + '</pubDate>')
        if p["image"]:
            chunks.append('<enclosure url="' + html.escape(p["image"], quote=True) + '" type="image/jpeg" />')
            chunks.append('<media:content url="' + html.escape(p["image"], quote=True) + '" medium="image" />')
        chunks += ['</item>']
    chunks += ['</channel>', '</rss>']

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(chunks) + "\n")
    print(f"Wrote {len(items)} Silver Palace announcement items to {OUT}")


if __name__ == "__main__":
    main()
