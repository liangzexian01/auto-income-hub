"""Fetch live AI Agent and automation use cases from Hacker News and GitHub."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "cases.json"

HN_URL = "https://hn.algolia.com/api/v1/search?query=AI%20agent%20workflow&tags=story&hitsPerPage=15"
GH_URL = "https://api.github.com/search/repositories?q=ai+agent+automation+in:description&sort=stars&order=desc&per_page=10"
DEVTO_URL = "https://dev.to/api/articles?tag=aiagent&per_page=10"
REDDIT_URL = "https://www.reddit.com/r/AI_Agents/top.json?limit=10&t=week"

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Sales & Marketing",
        (
            "sales",
            "marketing",
            "lead",
            "outreach",
            "crm",
            "seo",
            "social",
            "content",
            "growth",
            "ads",
            "email",
            "newsletter",
            "customer",
        ),
    ),
    (
        "Money & Finance",
        (
            "money",
            "finance",
            "trading",
            "crypto",
            "invoice",
            "billing",
            "tax",
            "accounting",
            "payment",
            "revenue",
            "pricing",
            "ecommerce",
            "shopify",
        ),
    ),
    (
        "DevOps & Coding",
        (
            "devops",
            "coding",
            "code",
            "github",
            "git",
            "ci/cd",
            "docker",
            "kubernetes",
            "deploy",
            "debug",
            "test",
            "cli",
            "sdk",
            "api",
            "mcp",
            "ide",
            "pr ",
            "pull request",
        ),
    ),
    (
        "Work & Operations",
        (
            "workflow",
            "automation",
            "automate",
            "scrape",
            "scraping",
            "browser",
            "spreadsheet",
            "excel",
            "notion",
            "slack",
            "calendar",
            "ops",
            "support",
            "document",
            "pdf",
            "assistant",
        ),
    ),
]


def classify_case(title: str, summary: str) -> str:
    """Assign a category based on keyword matching against title and summary."""
    haystack = f" {title} {summary} ".lower()
    for category, keywords in CATEGORY_RULES:
        for kw in keywords:
            if re.search(rf"(?<![a-z0-9]){re.escape(kw.strip())}(?![a-z0-9])", haystack):
                return category
    return "General"


def normalize_url(url: str) -> str:
    """Normalize URL for consistent deduplication."""
    return url.strip().rstrip("/")


def make_id(url: str) -> str:
    """Generate a stable short ID from the normalized URL."""
    return hashlib.sha256(normalize_url(url).encode("utf-8")).hexdigest()[:12]


def clean_text(text: str | None, max_len: int = 260) -> str:
    """Strip HTML tags, collapse whitespace, and truncate cleanly."""
    if not text:
        return ""
    stripped = re.sub(r"<[^>]+>", " ", text)
    collapsed = re.sub(r"\s+", " ", stripped).strip()
    if len(collapsed) <= max_len:
        return collapsed
    return collapsed[: max_len - 3].rstrip() + "..."


def fetch_json(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> dict[str, Any]:
    """Fetch JSON from a remote endpoint using stdlib urllib."""
    req_headers = {"User-Agent": "auto-income-hub/1.0 (+https://github.com)"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def fetch_hacker_news(now_iso: str) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch AI agent workflow stories from Hacker News Algolia API."""
    try:
        payload = fetch_json(HN_URL)
        items: list[dict[str, Any]] = []
        for hit in payload.get("hits", []):
            title = clean_text(hit.get("title"), max_len=160)
            if not title:
                continue
            object_id = str(hit.get("objectID", ""))
            url = hit.get("url") or f"https://news.ycombinator.com/item?id={object_id}"
            story_text = clean_text(hit.get("story_text"), max_len=240)
            points = int(hit.get("points") or 0)
            comments = int(hit.get("num_comments") or 0)
            summary = story_text or (
                f"Hacker News discussion on AI agent workflows ({points} points, {comments} comments)."
            )
            items.append(
                {
                    "id": make_id(url),
                    "title": title,
                    "url": normalize_url(url),
                    "source": "Hacker News",
                    "category": classify_case(title, summary),
                    "score": points,
                    "score_label": f"{points} pts",
                    "summary": summary,
                    "created_at": hit.get("created_at") or now_iso,
                    "fetched_at": now_iso,
                }
            )
        return items, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return [], f"Hacker News fetch failed: {exc}"


def fetch_github(now_iso: str) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch top AI agent automation repositories from GitHub Search API."""
    try:
        payload = fetch_json(
            GH_URL,
            headers={
                "User-Agent": "auto-income-hub",
                "Accept": "application/vnd.github+json",
            },
        )
        items: list[dict[str, Any]] = []
        for repo in payload.get("items", []):
            full_name = clean_text(repo.get("full_name"), max_len=120)
            url = repo.get("html_url") or ""
            if not full_name or not url:
                continue
            desc = clean_text(repo.get("description"), max_len=240)
            language = repo.get("language") or "Multi-language"
            stars = int(repo.get("stargazers_count") or 0)
            summary = desc or f"Open-source AI agent automation repository written in {language}."
            items.append(
                {
                    "id": make_id(url),
                    "title": full_name,
                    "url": normalize_url(url),
                    "source": "GitHub",
                    "category": classify_case(full_name, summary),
                    "score": stars,
                    "score_label": f"{stars:,} stars",
                    "summary": summary,
                    "created_at": repo.get("created_at") or now_iso,
                    "fetched_at": now_iso,
                }
            )
        return items, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return [], f"GitHub fetch failed: {exc}"


def fetch_devto(now_iso: str) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch AI agent articles from Dev.to public API."""
    try:
        payload = fetch_json(DEVTO_URL)
        items: list[dict[str, Any]] = []
        if not isinstance(payload, list):
            return [], "Dev.to unexpected payload"
        for art in payload:
            title = clean_text(art.get("title"), max_len=160)
            url = art.get("url") or ""
            if not title or not url:
                continue
            desc = clean_text(art.get("description"), max_len=240)
            reactions = int(art.get("public_reactions_count") or 0)
            summary = desc or f"Dev.to practical guide on AI agents ({reactions} reactions)."
            items.append(
                {
                    "id": make_id(url),
                    "title": title,
                    "url": normalize_url(url),
                    "source": "Dev.to",
                    "category": classify_case(title, summary),
                    "score": reactions,
                    "score_label": f"{reactions} likes",
                    "summary": summary,
                    "created_at": art.get("published_at") or now_iso,
                    "fetched_at": now_iso,
                }
            )
        return items, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return [], f"Dev.to fetch failed: {exc}"


def fetch_reddit(now_iso: str) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch top weekly posts from r/AI_Agents."""
    try:
        payload = fetch_json(
            REDDIT_URL,
            headers={"User-Agent": "auto-income-hub/1.0 (by /u/auto_income_hub)"},
        )
        children = payload.get("data", {}).get("children", [])
        items: list[dict[str, Any]] = []
        for child in children:
            post = child.get("data") or {}
            title = clean_text(post.get("title"), max_len=160)
            permalink = post.get("permalink") or ""
            url = f"https://www.reddit.com{permalink}" if permalink else (post.get("url") or "")
            if not title or not url:
                continue
            selftext = clean_text(post.get("selftext"), max_len=240)
            ups = int(post.get("ups") or 0)
            summary = selftext or f"Reddit r/AI_Agents discussion ({ups} upvotes)."
            items.append(
                {
                    "id": make_id(url),
                    "title": title,
                    "url": normalize_url(url),
                    "source": "Reddit",
                    "category": classify_case(title, summary),
                    "score": ups,
                    "score_label": f"{ups} ups",
                    "summary": summary,
                    "created_at": now_iso,
                    "fetched_at": now_iso,
                }
            )
        return items, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return [], f"Reddit fetch failed: {exc}"


def load_existing_cases() -> list[dict[str, Any]]:
    """Load previously saved cases from data/cases.json if present."""
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("cases"), list):
            return data["cases"]
    except (json.JSONDecodeError, OSError):
        return []
    return []


def fetch_and_save() -> dict[str, Any]:
    """Fetch cases from all sources, deduplicate by URL, merge, and save."""
    now_iso = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    existing = load_existing_cases()
    merged_by_url: dict[str, dict[str, Any]] = {}
    for item in existing:
        url = normalize_url(str(item.get("url", "")))
        if url:
            merged_by_url[url] = item

    hn_items, hn_err = fetch_hacker_news(now_iso)
    gh_items, gh_err = fetch_github(now_iso)
    devto_items, devto_err = fetch_devto(now_iso)
    reddit_items, reddit_err = fetch_reddit(now_iso)

    errors = [err for err in (hn_err, gh_err, devto_err, reddit_err) if err]
    fetched_items = hn_items + gh_items + devto_items + reddit_items

    new_count = 0
    for item in fetched_items:
        url = item["url"]
        if url not in merged_by_url:
            new_count += 1
        merged_by_url[url] = item

    if not merged_by_url and errors:
        raise RuntimeError("All sources failed: " + "; ".join(errors))

    cases = sorted(
        merged_by_url.values(),
        key=lambda x: (int(x.get("score") or 0), str(x.get("fetched_at") or "")),
        reverse=True,
    )

    payload = {
        "updated_at": now_iso,
        "total": len(cases),
        "sources": {
            "hacker_news": len(hn_items),
            "github": len(gh_items),
        },
        "cases": cases,
    }
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "total": len(cases),
        "new_count": new_count,
        "hn_count": len(hn_items),
        "gh_count": len(gh_items),
        "errors": errors,
        "updated_at": now_iso,
    }


if __name__ == "__main__":
    result = fetch_and_save()
    print(
        f"[fetch_cases] total={result['total']} new={result['new_count']} "
        f"hn={result['hn_count']} gh={result['gh_count']}"
    )
    for err in result["errors"]:
        print(f"[fetch_cases][warn] {err}")
