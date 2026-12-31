#!/usr/bin/env python3
"""Collect permitted RSS/Atom item metadata into an unpublished editorial queue.

No article body, image, or publisher description is copied. A human writes/edits
an original summary and approves each item before it is moved into the public feed.
"""
from __future__ import annotations
import json
import re
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "sources.json"
DRAFTS_FILE = ROOT / "data" / "pending" / "drafts.json"
ALLOWED_CATEGORIES = {
    "Model releases", "AI research", "Business use cases", "Incidents", "Regulation"
}


def clean(value: str, limit: int = 500) -> str:
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = re.sub(r"\s+", " ", value).strip()
    return value[:limit]


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def child_text(node: ET.Element, names: tuple[str, ...]) -> str:
    for child in list(node):
        if local_name(child.tag) in names and child.text:
            return child.text.strip()
    return ""


def parse_feed(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = [n for n in root.iter() if local_name(n.tag) in ("item", "entry")]
    parsed = []
    for item in items[:30]:
        title = child_text(item, ("title",))
        link = child_text(item, ("link",))
        if not link:
            for node in list(item):
                if local_name(node.tag) == "link":
                    href = node.attrib.get("href", "")
                    rel = node.attrib.get("rel", "alternate")
                    if href and rel == "alternate":
                        link = href
                        break
        guid = child_text(item, ("guid", "id")) or link
        published = child_text(item, ("pubdate", "published", "updated", "date"))
        if title and link:
            parsed.append({"title": clean(title, 240), "url": link.strip(), "guid": clean(guid, 500), "published_raw": clean(published, 100)})
    return parsed


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    config = load_json(SOURCES_FILE, {"sources": []})
    drafts = load_json(DRAFTS_FILE, [])
    known = {d.get("url") for d in drafts} | {d.get("guid") for d in drafts}
    added = []
    for source in config.get("sources", []):
        if not source.get("enabled") or not source.get("terms_reviewed"):
            continue
        category = source.get("category")
        if category not in ALLOWED_CATEGORIES:
            print(f"SKIP invalid category: {source.get('name', 'unnamed')}")
            continue
        feed_url = source.get("feed_url", "")
        parsed_url = urlparse(feed_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            print(f"SKIP non-HTTPS/invalid feed URL: {feed_url}")
            continue
        request = urllib.request.Request(feed_url, headers={"User-Agent": "AI-News-Radar/0.1 (+public link aggregator)"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = response.read(2_000_000)
            entries = parse_feed(payload)
        except (urllib.error.URLError, TimeoutError, ET.ParseError, ValueError) as exc:
            print(f"FEED ERROR {source.get('name', feed_url)}: {exc}")
            continue
        for entry in entries:
            if entry["url"] in known or entry["guid"] in known:
                continue
            article_host = urlparse(entry["url"]).netloc.lower()
            if not article_host or urlparse(entry["url"]).scheme != "https":
                continue
            draft = {
                "id": entry["url"],
                "category": category,
                "title": entry["title"],
                "summary": "",
                "source": source.get("name", article_host),
                "date": datetime.now(timezone.utc).date().isoformat(),
                "published_raw": entry["published_raw"],
                "url": entry["url"],
                "status": "needs_review",
                "editorial_note": "Verify the report, write an original summary, and approve before publishing."
            }
            added.append(draft)
            known.add(entry["url"])
            known.add(entry["guid"])
    if added:
        drafts = added + drafts
        DRAFTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        DRAFTS_FILE.write_text(json.dumps(drafts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Added {len(added)} new draft item(s). Public feed was not changed.")

if __name__ == "__main__":
    main()
