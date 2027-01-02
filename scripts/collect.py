#!/usr/bin/env python3
"""Collect permitted RSS/Atom metadata, deduplicate, and generate AI summaries."""
from __future__ import annotations
import json
import os
import re
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "sources.json"
DRAFTS_FILE = ROOT / "data" / "pending" / "drafts.json"
META_FILE = ROOT / "data" / "meta.json"
ALLOWED_CATEGORIES = [
    "Model releases", "AI research", "Business use cases", "Incidents", "Regulation"
]
AI_KEYWORDS = re.compile(
    r"\b(ai|artificial intelligence|indiaai|meity|llm|llms|genai|gpt|deepfake|deepfakes|machine learning|generative ai|language model|foundation model|frontier model|agentic|algorithmic)\b",
    re.IGNORECASE,
)


def clean(value: str, limit: int = 500) -> str:
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = re.sub(r"\s+", " ", value).strip()
    return value[:limit]


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def child_text(node: ET.Element, names: tuple[str, ...]) -> str:
    for child in list(node):
        if local_name(child.tag) in names and child.text:
            return child.text.strip()
    return ""


def parse_pub_date(raw: str) -> str:
    if not raw:
        return datetime.now(timezone.utc).date().isoformat()
    try:
        return parsedate_to_datetime(raw).date().isoformat()
    except Exception:
        pass
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
    except Exception:
        pass
    match = re.search(r"(\d{4}-\d{2}-\d{2})", raw)
    if match:
        return match.group(1)
    return datetime.now(timezone.utc).date().isoformat()


def parse_feed(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = [n for n in root.iter() if local_name(n.tag) in ("item", "entry")]
    parsed = []
    for item in items[:25]:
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
        if not link and guid.startswith("https://"):
            link = guid
        published = child_text(item, ("pubdate", "published", "updated", "date"))
        desc = child_text(item, ("description", "summary", "content"))
        if title and link:
            parsed.append({
                "title": clean(title, 240),
                "url": link.strip(),
                "guid": clean(guid, 500),
                "published_raw": clean(published, 100),
                "raw_desc": clean(desc, 600),
            })
    return parsed


def summarize_and_classify(title: str, raw_desc: str, default_cat: str, api_key: str) -> tuple[str, str]:
    if not api_key:
        return "", default_cat

    prompt = (
        "You are an AI news editor. Based only on the headline and snippet below, return valid JSON with two keys:\n"
        '1. "summary": A crisp, neutral 1-to-2 sentence summary in original wording (max 220 characters). Do not copy verbatim.\n'
        f'2. "category": Choose the single best match from {json.dumps(ALLOWED_CATEGORIES)}.\n\n'
        f"Headline: {title}\n"
        f"Snippet: {raw_desc or 'No snippet provided.'}"
    )

    host = "generativelanguage" + ".googleapis.com"
    path = "/v1beta/models/" + "gemini-3.5-flash" + ":generateContent"
    url = f"https://{host}{path}?key={api_key}"

    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}
    }).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        summary = clean(parsed.get("summary", ""), 260)
        cat = parsed.get("category", default_cat)
        if cat not in ALLOWED_CATEGORIES:
            cat = default_cat
        return summary, cat
    except Exception as exc:
        print(f"AI SUMMARY SKIP ({title[:40]}): {exc}")
        return "", default_cat


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    config = load_json(SOURCES_FILE, {"sources": []})
    drafts = load_json(DRAFTS_FILE, [])

    known_urls = {d.get("url") for d in drafts} | {d.get("guid") for d in drafts}
    known_titles = {normalize_title(d.get("title", "")) for d in drafts if d.get("title")}

    added = []
    ai_calls = 0

    for source in config.get("sources", []):
        if not source.get("enabled") or not source.get("terms_reviewed"):
            continue
        default_cat = source.get("category", "AI research")
        if default_cat not in ALLOWED_CATEGORIES:
            default_cat = "AI research"

        feed_url = source.get("feed_url", "")
        parsed_url = urlparse(feed_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            continue

        request = urllib.request.Request(
            feed_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AIUpdatesRadar/1.0)"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = response.read(2_000_000)
            entries = parse_feed(payload)
        except (urllib.error.URLError, TimeoutError, ET.ParseError, ValueError) as exc:
            print(f"FEED ERROR {source.get('name', feed_url)}: {exc}")
            continue

        for entry in entries:
            if source.get("must_match_ai"):
                haystack = f"{entry['title']} {entry.get('raw_desc', '')}"
                if not AI_KEYWORDS.search(haystack):
                    continue

            norm_t = normalize_title(entry["title"])
            if entry["url"] in known_urls or entry["guid"] in known_urls or norm_t in known_titles:
                continue
            article_host = urlparse(entry["url"]).netloc.lower()
            if not article_host or urlparse(entry["url"]).scheme != "https":
                continue

            summary, final_cat = "", default_cat
            if api_key and ai_calls < 15:
                summary, final_cat = summarize_and_classify(
                    entry["title"], entry["raw_desc"], default_cat, api_key
                )
                ai_calls += 1
                time.sleep(4)

            draft = {
                "id": entry["url"],
                "category": final_cat,
                "title": entry["title"],
                "summary": summary,
                "source": source.get("name", article_host),
                "date": parse_pub_date(entry["published_raw"]),
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "published_raw": entry["published_raw"],
                "url": entry["url"],
                "status": "needs_review",
                "editorial_note": "Verify summary and approve."
            }
            added.append(draft)
            known_urls.add(entry["url"])
            known_urls.add(entry["guid"])
            known_titles.add(norm_t)

    # Backfill existing items that have empty summaries
    backfilled = 0
    if api_key and ai_calls < 15:
        for item in drafts:
            if not item.get("summary") and ai_calls < 15:
                summary, final_cat = summarize_and_classify(
                    item.get("title", ""), "", item.get("category", "AI research"), api_key
                )
                if summary:
                    item["summary"] = summary
                    item["category"] = final_cat
                    backfilled += 1
                ai_calls += 1
                time.sleep(4)

       # Fix existing items so they use their real RSS published_raw date
    dates_fixed = 0
    for item in drafts:
        real_date = parse_pub_date(item.get("published_raw", ""))
        if item.get("published_raw") and item.get("date") != real_date:
            item["date"] = real_date
            dates_fixed += 1

    # Remove noisy general regulations that don't mention AI in their title
    before_count = len(drafts)
    drafts = [
        d for d in drafts
        if not (
            d.get("source", "").startswith("US Federal Register")
            and not AI_KEYWORDS.search(d.get("title", ""))
        )
    ]
    purged = before_count - len(drafts)

    # Always write the latest fetch timestamp for the homepage badge
    META_FILE.parent.mkdir(parents=True, exist_ok=True)
    META_FILE.write_text(
        json.dumps({"last_fetched": datetime.now(timezone.utc).isoformat()}, indent=2) + "\n",
        encoding="utf-8",
    )

    if added or backfilled or dates_fixed or purged:
        drafts = added + drafts
        DRAFTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        DRAFTS_FILE.write_text(json.dumps(drafts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"Added {len(added)} new item(s), backfilled {backfilled} summary/summaries, "
        f"fixed {dates_fixed} date(s) ({ai_calls} AI calls)."
    )


if __name__ == "__main__":
    main()
