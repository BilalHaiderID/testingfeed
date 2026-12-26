#!/usr/bin/env python3
"""Build category RSS 2.0 feeds from public RSS/Atom and YouTube channel feeds."""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime, format_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "sources.json"
OUT = ROOT / "feeds"
USER_AGENT = "BH-Media-Feeds/1.0 (+https://github.com/)"
MAX_ITEMS_PER_FEED = 100
TIMEOUT = 25

ATOM = "{http://www.w3.org/2005/Atom}"
CONTENT = "{http://purl.org/rss/1.0/modules/content/}"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        return response.read()

def youtube_channel_id(source):
    if source.get("channel_id"):
        return source["channel_id"]
    handle = source.get("handle")
    if not handle:
        return None
    page_url = "https://www.youtube.com/" + handle.lstrip("/")
    page = fetch(page_url).decode("utf-8", "replace")
    patterns = [
        r'"externalId"\s*:\s*"(UC[\w-]{20,})"',
        r'"channelId"\s*:\s*"(UC[\w-]{20,})"',
        r'<meta itemprop="channelId" content="(UC[\w-]{20,})"'
    ]
    for pattern in patterns:
        match = re.search(pattern, page)
        if match:
            return match.group(1)
    raise ValueError("Could not resolve YouTube channel ID; set channel_id manually")

def parse_date(value):
    if not value:
        return datetime.now(timezone.utc)
    try:
        dt = parsedate_to_datetime(value)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)

def child_text(node, names):
    for name in names:
        found = node.find(name)
        if found is not None:
            if name == ATOM + "link":
                href = found.attrib.get("href")
                if href:
                    return href
            return "".join(found.itertext()).strip()
    return ""

def parse_feed(data, source_name):
    root = ET.fromstring(data)
    items = []
    # RSS 2.0 / RSS 1.0
    for node in root.findall(".//item"):
        title = child_text(node, ["title"])
        link = child_text(node, ["link"])
        guid = child_text(node, ["guid"]) or link
        desc = child_text(node, ["description", CONTENT + "encoded"])
        date = child_text(node, ["pubDate", "{http://purl.org/dc/elements/1.1/}date"])
        if title and link:
            items.append(make_item(title, link, guid, desc, date, source_name))
    # Atom
    for node in root.findall(".//" + ATOM + "entry"):
        title = child_text(node, [ATOM + "title"])
        link = child_text(node, [ATOM + "link"])
        guid = child_text(node, [ATOM + "id"]) or link
        desc = child_text(node, [ATOM + "summary", ATOM + "content"])
        date = child_text(node, [ATOM + "published", ATOM + "updated"])
        if title and link:
            items.append(make_item(title, link, guid, desc, date, source_name))
    return items

def make_item(title, link, guid, desc, date, source_name):
    title = re.sub(r"\s+", " ", unescape(title)).strip()
    desc = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", desc or ""))).strip()
    return {
        "title": title[:300],
        "link": link.strip(),
        "guid": (guid or link).strip(),
        "description": desc[:1500],
        "date": parse_date(date),
        "source": source_name
    }

def escape(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;"))

def render_rss(title, category_id, items):
    now = format_datetime(datetime.now(timezone.utc))
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        '<channel>',
        f'<title>{escape("BH Media Feeds - " + title)}</title>',
        f'<link>https://github.com/</link>',
        f'<description>{escape("Notifications curated by BH Media Feeds: " + title)}</description>',
        f'<lastBuildDate>{now}</lastBuildDate>',
        f'<atom:link href="feeds/{escape(category_id)}.xml" rel="self" type="application/rss+xml"/>'
    ]
    for item in items[:MAX_ITEMS_PER_FEED]:
        lines.extend([
            '<item>',
            f'<title>{escape(item["title"])}</title>',
            f'<link>{escape(item["link"])}</link>',
            f'<guid isPermaLink="false">{escape(item["guid"])}</guid>',
            f'<description>{escape(item["description"] or ("Published by " + item["source"]))}</description>',
            f'<pubDate>{format_datetime(item["date"])}</pubDate>',
            f'<source>{escape(item["source"])}</source>',
            '</item>'
        ])
    lines.extend(['</channel>', '</rss>'])
    return "\n".join(lines) + "\n"

def main():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    all_items = []
    failures = []
    for category in config.get("categories", []):
        category_items = []
        for source in category.get("sources", []):
            name = source.get("name", "Unnamed source")
            try:
                if source.get("handle") or source.get("channel_id"):
                    channel_id = youtube_channel_id(source)
                    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + urllib.parse.quote(channel_id)
                else:
                    url = source["url"]
                data = fetch(url)
                parsed = parse_feed(data, name)
                category_items.extend(parsed)
                print(f"OK: {name}: {len(parsed)} item(s)")
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                print(f"WARN: {name}: {exc}", file=sys.stderr)
            time.sleep(0.2)
        # Deduplicate, newest first
        unique = {}
        for item in category_items:
            unique[item["guid"] or item["link"]] = item
        category_items = sorted(unique.values(), key=lambda x: x["date"], reverse=True)[:MAX_ITEMS_PER_FEED]
        (OUT / f'{category["id"]}.xml').write_text(
            render_rss(category["title"], category["id"], category_items), encoding="utf-8")
        all_items.extend(category_items)
        print(f"Wrote feeds/{category['id']}.xml ({len(category_items)} items)")
    unique_all = {}
    for item in all_items:
        unique_all[item["guid"] or item["link"]] = item
    all_items = sorted(unique_all.values(), key=lambda x: x["date"], reverse=True)[:MAX_ITEMS_PER_FEED]
    (OUT / "all.xml").write_text(render_rss("All topics", "all", all_items), encoding="utf-8")
    (OUT / "index.html").write_text(make_index(config), encoding="utf-8")
    if failures:
        print("\nSome sources failed (other feeds were still generated):", file=sys.stderr)
        for failure in failures:
            print(" - " + failure, file=sys.stderr)

def make_index(config):
    rows = []
    for category in config.get("categories", []):
        cid = escape(category["id"])
        title = escape(category["title"])
        rows.append(f'<li><a href="feeds/{cid}.xml">{title}</a> — <code>feeds/{cid}.xml</code></li>')
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BH Media Feeds</title><style>body{font:16px system-ui;max-width:760px;margin:3rem auto;padding:0 1rem;line-height:1.6}a{color:#1769aa}code{background:#eee;padding:.15rem .35rem;border-radius:4px}</style></head>
<body><h1>BH Media Feeds</h1><p>RSS notifications for dramas, movies, cybersecurity, technology, Linux and gaming.</p>
<h2>Feeds</h2><ul>""" + "".join(rows) + """<li><a href="feeds/all.xml">All topics</a> — <code>feeds/all.xml</code></li></ul>
<p>These feeds contain notifications and source links. They are not torrent feeds and do not provide video downloads.</p></body></html>"""

if __name__ == "__main__":
    main()
