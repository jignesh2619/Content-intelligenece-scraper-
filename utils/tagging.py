"""
Automatic Topic Tagging
=======================
Extracts meaningful topic tags from text using a hybrid approach:
1. RAKE algorithm (keyword extraction, no model needed)
2. Keyword matching against a predefined taxonomy
3. Fallback: TF-IDF style frequency analysis

No external ML model required — runs fully offline.

Install: pip install rake-nltk nltk
"""

import re
import math
from collections import Counter

try:
    from rake_nltk import Rake
    RAKE_AVAILABLE = True
except ImportError:
    RAKE_AVAILABLE = False

TOPIC_TAXONOMY = {
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "neural network": "Neural Networks",
    "artificial intelligence": "AI",
    " ai ": "AI",
    "natural language processing": "NLP",
    " nlp ": "NLP",
    "computer vision": "Computer Vision",
    "data science": "Data Science",
    "algorithm": "Algorithms",
    "python": "Python",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "transformer": "Transformers",
    "large language model": "LLMs",
    " llm": "LLMs",
    "reinforcement learning": "Reinforcement Learning",
    "scraping": "Web Scraping",
    "web scraping": "Web Scraping",
    "api": "APIs",
    "cloud": "Cloud Computing",
    "kubernetes": "DevOps",
    "docker": "DevOps",

    "health": "Healthcare",
    "medical": "Healthcare",
    "clinical": "Clinical Research",
    "cancer": "Oncology",
    "diabetes": "Diabetes",
    "mental health": "Mental Health",
    "cardiovascular": "Cardiology",
    "drug": "Pharmacology",
    "vaccine": "Vaccines",
    "genomic": "Genomics",
    "diagnosis": "Diagnostics",
    "treatment": "Treatment",
    "hospital": "Healthcare",
    "patient": "Patient Care",
    "covid": "COVID-19",
    "pandemic": "Public Health",

    "research": "Research",
    "study": "Research",
    "experiment": "Research",
    "climate": "Climate Science",
    "biology": "Biology",
    "chemistry": "Chemistry",
    "physics": "Physics",
    "neuroscience": "Neuroscience",

    "cricket": "Cricket",
    "football": "Football",
    "sport": "Sports",
    "fitness": "Fitness",
    "exercise": "Exercise",
    "nutrition": "Nutrition",

    "finance": "Finance",
    "investment": "Investing",
    "startup": "Startups",
    "market": "Markets",
    "economy": "Economics",
    "business": "Business",

    "education": "Education",
    "learning": "Learning",
    "student": "Education",
    "university": "Higher Education",
}


def extract_topics(text: str, max_tags: int = 8) -> list:
    """
    Main function. Combines taxonomy matching + RAKE extraction.
    Returns list of unique topic tag strings.

    Parameters
    ----------
    text     : Input text (title + first 2000 chars of content is ideal)
    max_tags : Maximum number of tags to return
    """
    if not text or not text.strip():
        return ["General"]

    text_clean = text[:5000]

    tags = set()

    text_lower = text_clean.lower()
    for keyword, tag in TOPIC_TAXONOMY.items():
        if keyword in text_lower:
            tags.add(tag)

    if RAKE_AVAILABLE and len(tags) < max_tags:
        rake_tags = _rake_extract(text_clean, max_results=max_tags - len(tags))
        tags.update(rake_tags)

    if len(tags) < 3:
        freq_tags = _frequency_extract(text_clean, max_results=5)
        tags.update(freq_tags)

    tag_list = sorted(tags)[:max_tags]
    return tag_list if tag_list else ["General"]


def _rake_extract(text: str, max_results: int = 5) -> list:
    """
    Use RAKE to extract multi-word phrases as additional tags.
    Returns title-cased phrases.
    """
    try:
        r = Rake(min_length=1, max_length=3)
        r.extract_keywords_from_text(text)
        phrases = r.get_ranked_phrases()[:max_results * 2]

        filtered = []
        stop_words = {"the", "a", "an", "is", "are", "was", "this", "that",
                      "with", "from", "have", "has", "been", "will", "which"}
        for phrase in phrases:
            words = phrase.lower().split()
            if len(words) <= 3 and not all(w in stop_words for w in words):
                filtered.append(phrase.title())
            if len(filtered) >= max_results:
                break

        return filtered
    except Exception:
        return []


def _frequency_extract(text: str, max_results: int = 5) -> list:
    """
    Simple frequency-based keyword extraction as a fallback.
    Extracts most common meaningful words (length > 5, not stopwords).
    """
    stop_words = {
        "about", "above", "after", "again", "against", "their", "there",
        "these", "those", "through", "under", "until", "while", "which",
        "where", "would", "could", "should", "being", "having", "doing",
        "other", "another", "however", "therefore", "although", "because",
        "since", "though", "unless", "whether", "between", "during",
    }

    words = re.findall(r"\b[a-z]{5,}\b", text.lower())
    meaningful = [w for w in words if w not in stop_words]
    most_common = Counter(meaningful).most_common(max_results * 2)

    seen = set()
    result = []
    for word, _ in most_common:
        titled = word.title()
        if titled.lower() not in seen:
            seen.add(titled.lower())
            result.append(titled)
        if len(result) >= max_results:
            break

    return result


if __name__ == "__main__":
    samples = [
        "Machine learning and deep learning have transformed artificial intelligence research in healthcare.",
        "This study examines the use of neural networks for cancer diagnosis using clinical data.",
        "How to scrape YouTube videos using Python and BeautifulSoup for data science projects.",
        "Exercise, nutrition and mental health: a comprehensive guide to cardiovascular fitness.",
    ]

    for text in samples:
        tags = extract_topics(text)
        print(f"\nText: {text[:70]}...")
        print(f"Tags: {tags}")
