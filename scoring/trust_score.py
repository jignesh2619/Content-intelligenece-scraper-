"""
Trust Score System
==================
Computes a reliability score [0.0 – 1.0] for any scraped content source.

Formula:
    Trust Score = weighted_sum(
        author_credibility   * 0.25,
        citation_score       * 0.20,
        domain_authority     * 0.20,
        recency_score        * 0.20,
        disclaimer_score     * 0.15,
    )

Each component is normalised to [0, 1] before weighting.
"""

from datetime import datetime, date
import re
import math


WEIGHTS = {
    "author_credibility":  0.25,
    "citation_score":      0.20,
    "domain_authority":    0.20,
    "recency_score":       0.20,
    "disclaimer_score":    0.15,
}

HIGH_AUTHORITY_DOMAINS = {
    "pubmed.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov", "nature.com",
    "science.org", "thelancet.com", "nejm.org", "bmj.com",
    "jamanetwork.com", "mayoclinic.org", "who.int", "cdc.gov", "nih.gov",
    "arxiv.org", "ieee.org", "acm.org", "scholar.google.com",
    "research.google.com", "openai.com", "deepmind.com",
    "reuters.com", "apnews.com", "bbc.com", "theguardian.com",
    "towardsdatascience.com", "machinelearningmastery.com",
    "distill.pub", "ruder.io",
}

LOW_AUTHORITY_DOMAINS = {
    "buzzfeed.com", "viral-health.com",
}

TRUSTED_YOUTUBE_CHANNELS = {
    "3blue1brown", "statquest with josh starmer", "andrej karpathy",
    "google", "deepmind", "mit opencourseware", "stanford",
    "sentdex", "two minute papers", "lex fridman",
    "the mayo clinic", "harvard medical school",
}

CREDENTIAL_PATTERNS = [
    r"\bmd\b", r"\bphd\b", r"\bm\.d\b", r"\bph\.d\b",
    r"\bdr\.?\s", r"\bprof(essor)?\b",
    r"\b(researcher|scientist|professor)\b",
]


def compute_trust_score(
    source_type: str,
    author: str,
    published_date: str,
    url: str,
    content: str,
    citation_count: int = 0,
    has_medical_disclaimer: bool = False,
    is_peer_reviewed: bool = False,
    view_count: int = 0,
) -> float:
    """
    Compute and return a normalised trust score [0.0 – 1.0].

    Parameters
    ----------
    source_type       : "blog" | "youtube" | "pubmed"
    author            : author/channel name string
    published_date    : ISO date string "YYYY-MM-DD" or year "YYYY"
    url               : source URL
    content           : raw content text
    citation_count    : number of outbound citations (blog) or in-citations (pubmed)
    has_medical_disclaimer : whether a disclaimer was detected
    is_peer_reviewed  : True for PubMed articles
    view_count        : YouTube view count (used as weak proxy for authority)
    """

    author_score = _author_credibility(author, source_type)
    citation_score = _citation_score(citation_count, source_type, is_peer_reviewed)
    domain_score = _domain_authority(url, source_type, view_count)
    recency_score = _recency_score(published_date, source_type)
    disclaimer_score = _disclaimer_score(
        has_medical_disclaimer, content, source_type, is_peer_reviewed
    )

    components = {
        "author_credibility": author_score,
        "citation_score":     citation_score,
        "domain_authority":   domain_score,
        "recency_score":      recency_score,
        "disclaimer_score":   disclaimer_score,
    }

    raw_score = sum(WEIGHTS[k] * v for k, v in components.items())

    penalties = _abuse_penalties(url, content, author, source_type)
    final_score = max(0.0, raw_score - penalties)

    if source_type == "pubmed":
        final_score = max(0.50, final_score)

    return min(1.0, final_score)


def _author_credibility(author: str, source_type: str) -> float:
    """
    Score: 0.0 – 1.0
    - Missing author → 0.2 (suspicious but not impossible)
    - Known credentialed author → 0.9–1.0
    - Named author without credentials → 0.5
    - Trusted YouTube channel → 0.85
    """
    if not author or author.strip().lower() in ("unknown", "", "none"):
        return 0.20

    author_lower = author.lower().strip()

    if source_type == "youtube":
        for trusted in TRUSTED_YOUTUBE_CHANNELS:
            if trusted in author_lower:
                return 0.90
        return 0.55

    has_credentials = any(
        re.search(p, author_lower) for p in CREDENTIAL_PATTERNS
    )
    if has_credentials:
        return 0.90

    author_count = author.count(",") + 1
    if author_count >= 3:
        return 0.75

    return 0.55


def _citation_score(citation_count: int, source_type: str,
                    is_peer_reviewed: bool) -> float:
    """
    Score: 0.0 – 1.0
    Uses logarithmic scaling so 1 citation != 0, 1000 citations != everything.

    Thresholds by source type:
    - Blog: 0–20 outbound links (more = more sourced)
    - PubMed: 0–500 in-citations (log-scaled)
    - YouTube: always 0 (no citations), so use peer_reviewed flag
    """
    if is_peer_reviewed:
        return 1.0

    if citation_count <= 0:
        return 0.10

    if source_type == "pubmed":
        return min(1.0, math.log10(citation_count + 1) / math.log10(501))

    if source_type == "blog":
        return min(1.0, math.log10(citation_count + 1) / math.log10(21))

    return 0.40


def _domain_authority(url: str, source_type: str, view_count: int = 0) -> float:
    """
    Score: 0.0 – 1.0
    Checks URL against trusted/untrusted domain lists.
    For YouTube, uses view_count as a weak authority proxy.
    """
    if source_type == "pubmed":
        return 1.0

    if source_type == "youtube":
        if view_count <= 0:
            return 0.40
        return min(1.0, 0.30 + (math.log10(view_count + 1) / math.log10(10_000_001)) * 0.70)

    domain = _extract_domain(url)
    if domain in HIGH_AUTHORITY_DOMAINS:
        return 0.95
    if domain in LOW_AUTHORITY_DOMAINS:
        return 0.10

    if any(domain.endswith(tld) for tld in [".edu", ".gov", ".ac.uk", ".ac.in"]):
        return 0.85
    if domain.endswith(".org"):
        return 0.65

    return 0.45


def _recency_score(published_date: str, source_type: str) -> float:
    """
    Score: 0.0 – 1.0
    Penalises old content. Decay rates differ by source type:
    - Medical/health content: faster decay (accuracy critical)
    - General blog: slower decay
    - Academic: slower decay (foundational work stays relevant)

    Edge case: missing date → 0.3 (can't verify recency)
    """
    if not published_date or published_date in ("Unknown", ""):
        return 0.30

    year_match = re.search(r"(\d{4})", str(published_date))
    if not year_match:
        return 0.30

    try:
        year = int(year_match.group(1))
        current_year = datetime.now().year
        age_years = max(0, current_year - year)
    except Exception:
        return 0.30

    if source_type == "pubmed":
        return max(0.50, 1.0 - (age_years * 0.025))
    else:
        return max(0.10, 1.0 - (age_years * 0.07))


def _disclaimer_score(has_disclaimer: bool, content: str,
                      source_type: str, is_peer_reviewed: bool) -> float:
    """
    Score: 0.0 – 1.0
    Rewards medical disclaimers on health content.
    Penalises health content that makes strong claims without a disclaimer.
    """
    if is_peer_reviewed:
        return 1.0

    health_keywords = [
        "health", "medical", "disease", "treatment", "diagnosis",
        "medication", "therapy", "symptoms", "cure", "drug",
        "vaccine", "cancer", "diabetes", "heart", "mental health"
    ]
    is_health_content = any(kw in content.lower()[:3000] for kw in health_keywords)

    if not is_health_content:
        return 0.80

    if has_disclaimer:
        return 0.95
    else:
        return 0.20


def _abuse_penalties(url: str, content: str, author: str, source_type: str) -> float:
    """
    Returns total penalty to subtract from the raw score.
    Detects common manipulation patterns.
    """
    penalty = 0.0
    content_lower = content.lower()

    words = re.findall(r"\b\w+\b", content_lower)
    if len(words) > 100:
        word_freq = {}
        for w in words:
            if len(w) > 4:
                word_freq[w] = word_freq.get(w, 0) + 1
        max_freq = max(word_freq.values()) if word_freq else 0
        density = max_freq / len(words)
        if density > 0.05:
            penalty += 0.15

    clickbait_patterns = [
        r"\byou won'?t believe\b",
        r"\b(shocking|mind-?blowing|amazing) (truth|secret|trick)\b",
        r"\bdoctors hate\b",
        r"\b(this one weird trick|one simple trick)\b",
        r"\bmiracle cure\b",
    ]
    if any(re.search(p, content_lower[:500]) for p in clickbait_patterns):
        penalty += 0.20

    if source_type != "youtube" and (not author or author.strip() == "Unknown"):
        penalty += 0.10

    if len(content) < 300 and source_type == "blog":
        penalty += 0.15

    domain = _extract_domain(url)
    is_low_authority = domain in LOW_AUTHORITY_DOMAINS
    has_medical_claims = any(kw in content_lower[:1000] for kw in
                              ["cure", "treatment", "diagnosis", "heals"])
    if is_low_authority and has_medical_claims:
        penalty += 0.25

    return penalty


def _extract_domain(url: str) -> str:
    """Extract the domain from a URL."""
    match = re.search(r"https?://(?:www\.)?([^/]+)", url)
    return match.group(1).lower() if match else ""


def explain_score(source_type, author, published_date, url, content,
                  citation_count=0, has_medical_disclaimer=False,
                  is_peer_reviewed=False, view_count=0) -> dict:
    """Return a breakdown of each component for debugging."""
    return {
        "author_credibility":  round(_author_credibility(author, source_type), 3),
        "citation_score":      round(_citation_score(citation_count, source_type, is_peer_reviewed), 3),
        "domain_authority":    round(_domain_authority(url, source_type, view_count), 3),
        "recency_score":       round(_recency_score(published_date, source_type), 3),
        "disclaimer_score":    round(_disclaimer_score(has_medical_disclaimer, content, source_type, is_peer_reviewed), 3),
        "penalties":           round(_abuse_penalties(url, content, author, source_type), 3),
        "weights":             WEIGHTS,
    }


if __name__ == "__main__":
    test_cases = [
        {
            "label": "High quality PubMed article",
            "kwargs": dict(source_type="pubmed", author="Smith J, Jones A et al.",
                           published_date="2023", url="https://pubmed.ncbi.nlm.nih.gov/123/",
                           content="This study investigates...", citation_count=42,
                           has_medical_disclaimer=True, is_peer_reviewed=True),
        },
        {
            "label": "Good tech blog (Towards Data Science)",
            "kwargs": dict(source_type="blog", author="Jane Doe, PhD",
                           published_date="2024-03-15",
                           url="https://towardsdatascience.com/something",
                           content="Machine learning is a field of AI..." * 50,
                           citation_count=12),
        },
        {
            "label": "Suspicious health blog (no author, no disclaimer)",
            "kwargs": dict(source_type="blog", author="",
                           published_date="2019-01-01",
                           url="https://viral-health.com/miracle-cure",
                           content="This miracle cure will shock your doctor! Treatment diagnosis heals cancer.",
                           citation_count=0, has_medical_disclaimer=False),
        },
        {
            "label": "3Blue1Brown YouTube",
            "kwargs": dict(source_type="youtube", author="3Blue1Brown",
                           published_date="2023-05-10",
                           url="https://youtube.com/watch?v=abc",
                           content="In this video we explore neural networks...",
                           view_count=5_000_000),
        },
    ]

    for tc in test_cases:
        score = compute_trust_score(**tc["kwargs"])
        breakdown = explain_score(**tc["kwargs"])
        print(f"\n{tc['label']}")
        print(f"  Final score: {score:.3f}")
        for k, v in breakdown.items():
            if k != "weights":
                print(f"  {k}: {v}")
