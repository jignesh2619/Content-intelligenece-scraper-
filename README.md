# 🔍 Content Intelligence & Trust Scoring System

A multi-source data scraping pipeline that takes plain-English topics, automatically finds relevant blog articles, YouTube videos, and PubMed research papers, scores each source for trustworthiness using a custom 5-factor algorithm, uses **Gemini AI** to summarize content and detect bias, then generates a fully interactive **HTML dashboard**.

Built as part of the Jetty AI internship assignment.

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install requests beautifulsoup4 youtube-transcript-api rake-nltk nltk google-generativeai ddgs
python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt'); nltk.download('punkt_tab')"
```

### 2. Add your Gemini API key

Open `scoring/summarizer.py` and set your key on line 18:

```python
GEMINI_API_KEY = "your_key_here"
```

> Get a free key at https://aistudio.google.com/app/apikey
> The system works without a key too — falls back to extractive summarization.

### 3. Run

```bash
python main.py
```

### 4. Open the dashboard

```
output/dashboard.html
```

Open this file in any browser — no server needed.

---

## ✨ Features

- **Topic Mode** — type any topic in plain English and the system finds sources automatically
- **URL Mode** — paste your own URLs for manual scraping
- **Multi-source** — blogs, YouTube videos, and PubMed papers in one run
- **5-factor trust scoring** — author credibility, citations, domain authority, recency, disclaimers
- **Gemini AI summaries** — 3-sentence summary + key claims per source
- **Bias detection** — Gemini flags promotional content and unsupported claims
- **Interactive dashboard** — dark mode, sticky topic tabs, filter, live search, animated trust bars
- **Graceful error handling** — 403-blocked sites skipped cleanly, pipeline never crashes

---

## 📁 Project Structure

```
project/
├── main.py                     ← Interactive CLI — run this
├── generate_dashboard.py       ← HTML dashboard generator
├── scraper/
│   ├── blog_scraper.py         ← BeautifulSoup blog scraper
│   ├── youtube_scraper.py      ← oEmbed + transcript API scraper
│   ├── pubmed_scraper.py       ← NCBI E-utilities API scraper
│   └── topic_search.py         ← DuckDuckGo search + fallback topic library
├── scoring/
│   ├── trust_score.py          ← 5-factor trust scoring algorithm
│   └── summarizer.py           ← Gemini AI summarizer + bias detector
├── utils/
│   ├── tagging.py              ← Automatic topic tagging (RAKE + taxonomy)
│   └── chunking.py             ← Content chunking
└── output/
    ├── scraped_data.json        ← Combined raw scrape output
    ├── enriched_data.json       ← Final output with AI summaries + scores
    └── dashboard.html           ← Interactive visual dashboard
```

---

## 🧠 How It Works

### Topic Search (3-layer fallback)

1. **Curated library** — 25+ pre-verified topics with hand-picked reliable URLs
2. **DuckDuckGo search** — real-time web search filtered to trusted domains
3. **Fuzzy matching** — matches your query to the closest topic using Jaccard similarity + substring bonus

**Default per topic:** 5 blogs + 3 YouTube + 2 PubMed = **10 sources**

### Blocked Domains

The following are blocked (paywalled or return 403):
`medium.com` · `substack.com` · `bloomberg.com` · `wsj.com` · `nytimes.com` · `ft.com` · `forbes.com` · `businessinsider.com`

### Trust Score Formula

```
Trust = (Author × 0.25) + (Citations × 0.20) + (Domain × 0.20) + (Recency × 0.20) + (Disclaimer × 0.15) − Penalties
```

| Component | What it measures |
|---|---|
| Author Credibility | Credential detection (PhD, MD, Dr.). Missing author → penalty |
| Citation Score | Outbound links for blogs. PubMed in-citation count via elink API |
| Domain Authority | Curated trusted domain list. `.gov` / `.edu` get a boost |
| Recency | Age-based decay. Medical content decays faster |
| Disclaimer | Health content without disclaimer scores 0.20. Peer-reviewed → 1.0 |

Abuse penalties: clickbait −0.20, keyword stuffing −0.15, missing author −0.10. Score clamped to [0.0, 1.0].

### Gemini AI

Each source goes through **Gemini 2.5 Flash** (auto-detected from a cascade of 5 model names — adapts automatically if Google deprecates a model). Returns a 3-sentence summary, 3 key claims, and a bias flag with explanation.

---

## 📊 Output Schema

```json
{
  "source_url": "https://...",
  "source_type": "blog | youtube | pubmed",
  "title": "...",
  "author": "...",
  "published_date": "2024-01-15",
  "language": "en",
  "region": "US",
  "topic_label": "how does machine learning work",
  "trust_score": 0.78,
  "trust_breakdown": { "author": 0.8, "citation": 0.6, "domain": 0.9, "recency": 0.7, "disclaimer": 0.5 },
  "ai_summary": "...",
  "key_claims": ["claim 1", "claim 2", "claim 3"],
  "bias_flag": false,
  "bias_reason": ""
}
```

---

## 🛠️ Tech Stack

| Component | Tool |
|---|---|
| Blog scraping | `requests` + `BeautifulSoup4` |
| YouTube | oEmbed API + `youtube-transcript-api` |
| PubMed | NCBI E-utilities API (free, no key needed) |
| Web search | `ddgs` (DuckDuckGo) |
| AI summarization | Google Gemini 2.5 Flash |
| Dashboard | Vanilla HTML/CSS/JS |

---

## 📝 License

MIT
