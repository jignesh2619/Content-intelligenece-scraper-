"""
Blog Scraper — extracts structured content from blog posts.
Uses requests + BeautifulSoup. Works on most standard blog platforms.
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
import re
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from utils.tagging import extract_topics
from utils.chunking import chunk_text
from scoring.trust_score import compute_trust_score


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

CONTENT_TAGS = ["article", "main", "div.post-content", "div.entry-content", "div.article-body"]

NOISE_TAGS = ["nav", "header", "footer", "aside", "script", "style",
              "form", "iframe", ".sidebar", ".advertisement", ".ads"]


BLOCKED_SCRAPING = [
    "medium.com", "substack.com", "bloomberg.com", "wsj.com",
    "nytimes.com", "ft.com", "economist.com", "technologyreview.com",
]


def scrape_blog(url: str) -> dict:
    """Scrape a single blog post URL and return structured JSON."""
    if any(blocked in url for blocked in BLOCKED_SCRAPING):
        print(f"[SKIP] {url} — site blocks scrapers (403). Skipping.")
        return None

    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            print(f"[SKIP] {url} — 403 Forbidden (site blocks scrapers). Skipping.")
        else:
            print(f"[ERROR] Failed to fetch {url}: {e}")
        return None
    except requests.RequestException as e:
        print(f"[ERROR] Failed to fetch {url}: {e}")
        return None

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["nav", "header", "footer", "aside", "script",
                     "style", "form", "iframe"]):
        tag.decompose()

    title = ""
    og_title = soup.find("meta", property="og:title")
    if og_title:
        title = og_title.get("content", "")
    elif soup.find("h1"):
        title = soup.find("h1").get_text(strip=True)
    elif soup.title:
        title = soup.title.get_text(strip=True)

    author = _extract_author(soup)

    published_date = _extract_date(soup)

    lang = soup.find("html").get("lang", "en") if soup.find("html") else "en"
    language = lang.split("-")[0].lower()

    region = _extract_region(soup, lang)

    raw_text = _extract_content(soup)

    topic_tags = extract_topics(title + " " + raw_text[:2000])

    content_chunks = chunk_text(raw_text)

    trust_score = compute_trust_score(
        source_type="blog",
        author=author,
        published_date=published_date,
        url=url,
        content=raw_text,
        citation_count=_count_citations(soup),
        has_medical_disclaimer=_has_medical_disclaimer(raw_text),
    )

    return {
        "source_url": url,
        "source_type": "blog",
        "title": title,
        "author": author if author else "Unknown",
        "published_date": published_date if published_date else "Unknown",
        "language": language,
        "region": region,
        "topic_tags": topic_tags,
        "trust_score": round(trust_score, 3),
        "content_chunks": content_chunks,
    }


def _extract_author(soup: BeautifulSoup) -> str:
    """Try multiple strategies to find the author."""
    import json
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, list):
                data = data[0]
            author = data.get("author", {})
            if isinstance(author, dict):
                return author.get("name", "")
            if isinstance(author, list) and author:
                return author[0].get("name", "")
        except Exception:
            pass

    for meta_name in ["author", "article:author", "dc.creator"]:
        tag = soup.find("meta", {"name": meta_name}) or soup.find("meta", {"property": meta_name})
        if tag and tag.get("content"):
            return tag["content"].strip()

    for selector in [".author", ".byline", '[rel="author"]', ".post-author"]:
        el = soup.select_one(selector)
        if el:
            return el.get_text(strip=True)[:100]

    return ""


def _extract_date(soup: BeautifulSoup) -> str:
    """Extract publication date from various meta sources."""
    import json

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, list):
                data = data[0]
            date = data.get("datePublished") or data.get("dateModified")
            if date:
                return date[:10]
        except Exception:
            pass

    for prop in ["article:published_time", "og:article:published_time",
                 "datePublished", "DC.date"]:
        tag = soup.find("meta", {"property": prop}) or soup.find("meta", {"name": prop})
        if tag and tag.get("content"):
            return tag["content"][:10]

    time_el = soup.find("time")
    if time_el:
        return time_el.get("datetime", time_el.get_text(strip=True))[:10]

    return ""


def _extract_region(soup: BeautifulSoup, lang: str) -> str:
    """Guess region from lang tag or og:locale."""
    og_locale = soup.find("meta", {"property": "og:locale"})
    if og_locale and og_locale.get("content"):
        locale = og_locale["content"]
        parts = locale.split("_")
        if len(parts) > 1:
            return parts[1]
    if "-" in lang:
        return lang.split("-")[1].upper()
    return "Unknown"


def _extract_content(soup: BeautifulSoup) -> str:
    """Find the main article body and return cleaned text."""
    for selector in ["article", "main", '[role="main"]',
                     ".post-content", ".entry-content",
                     ".article-body", ".content"]:
        el = soup.select_one(selector)
        if el:
            return el.get_text(separator="\n", strip=True)

    divs = soup.find_all("div")
    if divs:
        best = max(divs, key=lambda d: len(d.get_text()))
        return best.get_text(separator="\n", strip=True)

    return soup.get_text(separator="\n", strip=True)


def _count_citations(soup: BeautifulSoup) -> int:
    """Count hyperlinks that look like citations/references."""
    links = soup.find_all("a", href=True)
    external = [l for l in links if l["href"].startswith("http")
                and "javascript" not in l["href"]]
    return len(external)


def _has_medical_disclaimer(text: str) -> bool:
    """Check if article contains a medical/professional disclaimer."""
    patterns = [
        r"not (a )?medical advice",
        r"consult (a |your )?(doctor|physician|professional)",
        r"this (article|content|post) is for informational",
        r"disclaimer",
        r"not intended to (diagnose|treat|cure)",
    ]
    text_lower = text.lower()
    return any(re.search(p, text_lower) for p in patterns)


if __name__ == "__main__":
    import json

    BLOG_URLS = [
        "https://towardsdatascience.com/an-overview-of-the-landscape-of-machine-learning-fd6c9a2a3a13",
        "https://machinelearningmastery.com/what-is-machine-learning/",
        "https://www.healthline.com/nutrition/10-benefits-of-exercise",
    ]

    results = []
    for url in BLOG_URLS:
        print(f"Scraping: {url}")
        data = scrape_blog(url)
        if data:
            results.append(data)
            print(f"  ✓ Got {len(data['content_chunks'])} chunks, trust={data['trust_score']}")

    os.makedirs("../output", exist_ok=True)
    with open("../output/blogs.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(results)} blogs to output/blogs.json")
