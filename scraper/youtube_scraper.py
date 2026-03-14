"""
YouTube Scraper — extracts metadata + transcript from YouTube videos.
Uses youtube-transcript-api for transcripts and requests for metadata.

Install:
    pip install youtube-transcript-api requests beautifulsoup4
"""

import re
import json
import requests
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from utils.tagging import extract_topics
from utils.chunking import chunk_text
from scoring.trust_score import compute_trust_score

try:
    from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled
    TRANSCRIPT_AVAILABLE = True
except ImportError:
    TRANSCRIPT_AVAILABLE = False
    print("[WARN] youtube-transcript-api not installed. Transcripts will be skipped.")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def extract_video_id(url: str) -> str:
    """Extract YouTube video ID from various URL formats."""
    patterns = [
        r"(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract video ID from URL: {url}")


def get_video_metadata(video_id: str) -> dict:
    """
    Fetch YouTube metadata via oembed API (no API key needed).
    For full metadata (views, likes, channel subscribers) you'd need
    the YouTube Data API v3 with a free key.
    """
    oembed_url = f"https://www.youtube.com/oembed?url=https://youtube.com/watch?v={video_id}&format=json"
    try:
        response = requests.get(oembed_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"[WARN] oembed fetch failed for {video_id}: {e}")
        return {}


def get_page_metadata(video_id: str) -> dict:
    """
    Scrape the YouTube watch page for additional metadata:
    publish date, description, view count.
    Note: YouTube's HTML structure changes frequently — this may need updates.
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        html = response.text
    except Exception as e:
        print(f"[WARN] Page fetch failed: {e}")
        return {}

    metadata = {}

    date_match = re.search(r'"publishDate":"([^"]+)"', html)
    if date_match:
        metadata["published_date"] = date_match.group(1)[:10]

    desc_match = re.search(r'"shortDescription":"(.*?)"(?:,"isCrawlable")', html, re.DOTALL)
    if desc_match:
        raw = desc_match.group(1)
        metadata["description"] = raw.replace("\\n", "\n").replace('\\"', '"')[:2000]

    views_match = re.search(r'"viewCount":"(\d+)"', html)
    if views_match:
        metadata["view_count"] = int(views_match.group(1))

    lang_match = re.search(r'"defaultAudioLanguage":"([^"]+)"', html)
    if lang_match:
        metadata["language"] = lang_match.group(1).split("-")[0]

    return metadata


def get_transcript(video_id: str) -> tuple[str, str]:
    """
    Fetch transcript text and detected language.
    Returns (transcript_text, language_code).
    """
    if not TRANSCRIPT_AVAILABLE:
        return "", "en"

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        try:
            transcript = transcript_list.find_manually_created_transcript(["en"])
        except Exception:
            transcript = transcript_list.find_generated_transcript(["en"])

        entries = transcript.fetch()
        full_text = " ".join(entry["text"] for entry in entries)
        language = transcript.language_code.split("-")[0]
        return full_text, language

    except (NoTranscriptFound, TranscriptsDisabled):
        print(f"[INFO] No transcript available for {video_id}")
        return "", "en"
    except Exception as e:
        print(f"[WARN] Transcript error for {video_id}: {e}")
        return "", "en"


def scrape_youtube(url: str) -> dict:
    """Scrape a YouTube video and return structured JSON."""
    video_id = extract_video_id(url)
    print(f"  Video ID: {video_id}")

    oembed = get_video_metadata(video_id)
    page_meta = get_page_metadata(video_id)
    transcript_text, lang = get_transcript(video_id)

    channel_name = oembed.get("author_name", "Unknown")
    title = oembed.get("title", "")
    published_date = page_meta.get("published_date", "Unknown")
    description = page_meta.get("description", "")
    language = page_meta.get("language", lang) or "en"
    view_count = page_meta.get("view_count", 0)

    content = transcript_text if transcript_text else description
    if not content:
        content = title

    tag_input = f"{title} {description[:500]} {transcript_text[:1000]}"
    topic_tags = extract_topics(tag_input)

    content_chunks = chunk_text(content)

    trust_score = compute_trust_score(
        source_type="youtube",
        author=channel_name,
        published_date=published_date,
        url=url,
        content=content,
        citation_count=0,
        has_medical_disclaimer=_has_medical_disclaimer(description + transcript_text[:2000]),
        view_count=view_count,
    )

    return {
        "source_url": url,
        "source_type": "youtube",
        "video_id": video_id,
        "title": title,
        "author": channel_name,
        "published_date": published_date,
        "language": language,
        "region": "Unknown",
        "topic_tags": topic_tags,
        "trust_score": round(trust_score, 3),
        "transcript_available": bool(transcript_text),
        "content_chunks": content_chunks,
    }


def _has_medical_disclaimer(text: str) -> bool:
    patterns = [
        r"not medical advice",
        r"consult (a |your )?(doctor|physician)",
        r"for informational purposes",
        r"not intended to (diagnose|treat)",
        r"disclaimer",
    ]
    text_lower = text.lower()
    return any(re.search(p, text_lower) for p in patterns)


if __name__ == "__main__":
    YOUTUBE_URLS = [
        "https://www.youtube.com/watch?v=aircAruvnKk",
        "https://www.youtube.com/watch?v=ukzFI9rgwfU",
    ]

    results = []
    for url in YOUTUBE_URLS:
        print(f"\nScraping: {url}")
        data = scrape_youtube(url)
        if data:
            results.append(data)
            print(f"  ✓ Channel: {data['author']}, trust={data['trust_score']}")

    os.makedirs("../output", exist_ok=True)
    with open("../output/youtube.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(results)} videos to output/youtube.json")
