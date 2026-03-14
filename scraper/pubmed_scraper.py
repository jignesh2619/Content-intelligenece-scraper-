"""
PubMed Scraper — uses the free NCBI E-utilities API (no key needed for light use).
Extracts: title, authors, journal, abstract, publication year, citations.

No API key required for up to 3 requests/second.
For heavier use: register at https://www.ncbi.nlm.nih.gov/account/ for a free key.
"""

import requests
import re
import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from utils.tagging import extract_topics
from utils.chunking import chunk_text
from scoring.trust_score import compute_trust_score

EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
HEADERS = {"User-Agent": "DataScrapingAssignment/1.0 (student project)"}


def extract_pmid(url_or_id: str) -> str:
    """
    Extract PubMed ID from various input formats:
    - Full URL:  https://pubmed.ncbi.nlm.nih.gov/12345678/
    - Short URL: https://pubmed.ncbi.nlm.nih.gov/12345678
    - Raw PMID:  12345678
    """
    match = re.search(r"(\d{7,9})", url_or_id)
    if match:
        return match.group(1)
    raise ValueError(f"Could not extract PMID from: {url_or_id}")


def fetch_pubmed_xml(pmid: str) -> dict:
    """
    Fetch article data from NCBI efetch API in JSON-like dict.
    Uses the esummary endpoint for quick metadata + efetch for full abstract.
    """
    summary_url = (
        f"{EUTILS_BASE}/esummary.fcgi"
        f"?db=pubmed&id={pmid}&retmode=json"
    )
    try:
        r = requests.get(summary_url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        summary = r.json()["result"][pmid]
    except Exception as e:
        print(f"[ERROR] esummary failed for PMID {pmid}: {e}")
        summary = {}

    abstract = ""
    fetch_url = (
        f"{EUTILS_BASE}/efetch.fcgi"
        f"?db=pubmed&id={pmid}&rettype=abstract&retmode=text"
    )
    try:
        r = requests.get(fetch_url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        abstract = r.text.strip()
    except Exception as e:
        print(f"[WARN] efetch failed for PMID {pmid}: {e}")

    return {"summary": summary, "abstract": abstract}


def parse_authors(summary: dict) -> str:
    """Parse author list from esummary result."""
    authors = summary.get("authors", [])
    if not authors:
        return "Unknown"
    names = [a.get("name", "") for a in authors if a.get("authtype") == "Author"]
    if not names:
        names = [a.get("name", "") for a in authors]
    if len(names) > 3:
        return ", ".join(names[:3]) + " et al."
    return ", ".join(names)


def get_citation_count(pmid: str) -> int:
    """
    Get approximate citation count using PubMed's elink API.
    Returns count of articles that cite this PMID.
    Note: This only counts citations within PubMed — real count may be higher.
    """
    link_url = (
        f"{EUTILS_BASE}/elink.fcgi"
        f"?dbfrom=pubmed&linkname=pubmed_pubmed_citedin&id={pmid}&retmode=json"
    )
    try:
        r = requests.get(link_url, headers=HEADERS, timeout=10)
        r.raise_for_status()
        data = r.json()
        link_sets = data.get("linksets", [])
        if link_sets:
            link_set_dbs = link_sets[0].get("linksetdbs", [])
            if link_set_dbs:
                links = link_set_dbs[0].get("links", [])
                return len(links)
    except Exception:
        pass
    return 0


def scrape_pubmed(url_or_pmid: str) -> dict:
    """Scrape a PubMed article and return structured JSON."""
    pmid = extract_pmid(url_or_pmid)
    canonical_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    print(f"  PMID: {pmid}")

    data = fetch_pubmed_xml(pmid)
    summary = data["summary"]
    abstract_text = data["abstract"]

    if not isinstance(summary, dict):
        summary = {}

    title = summary.get("title", f"PubMed Article {pmid}").replace("[", "").replace("]", "")
    authors = parse_authors(summary)
    journal = summary.get("fulljournalname", summary.get("source", "Unknown"))
    pub_date = str(summary.get("pubdate", "Unknown"))[:4]

    lang_raw = summary.get("lang", ["eng"])
    language = lang_raw[0] if isinstance(lang_raw, list) and lang_raw else "en"
    if language == "eng":
        language = "en"

    pub_types = [pt.get("value", "") for pt in summary.get("pubtype", []) if isinstance(pt, dict)]

    citation_count = get_citation_count(pmid)

    full_content = f"{title}\n\n{abstract_text}"

    topic_tags = extract_topics(full_content)

    content_chunks = chunk_text(abstract_text)

    trust_score = compute_trust_score(
        source_type="pubmed",
        author=authors,
        published_date=pub_date,
        url=canonical_url,
        content=full_content,
        citation_count=citation_count,
        has_medical_disclaimer=True,
        is_peer_reviewed=True,
    )

    return {
        "source_url": canonical_url,
        "source_type": "pubmed",
        "pmid": pmid,
        "title": title,
        "author": authors,
        "journal": journal,
        "publication_types": pub_types,
        "published_date": pub_date,
        "language": language,
        "region": "Unknown",
        "topic_tags": topic_tags,
        "citation_count": citation_count,
        "trust_score": round(trust_score, 3),
        "content_chunks": content_chunks,
    }


if __name__ == "__main__":
    PUBMED_ARTICLES = [
        "https://pubmed.ncbi.nlm.nih.gov/33390085/",
    ]

    results = []
    for url in PUBMED_ARTICLES:
        print(f"\nScraping: {url}")
        data = scrape_pubmed(url)
        if data:
            results.append(data)
            print(f"  ✓ '{data['title'][:60]}...'")
            print(f"    Authors: {data['author']}")
            print(f"    Journal: {data['journal']}")
            print(f"    Citations: {data['citation_count']}, trust={data['trust_score']}")

    os.makedirs("../output", exist_ok=True)
    with open("../output/pubmed.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(results)} articles to output/pubmed.json")
