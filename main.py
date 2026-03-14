"""
Data Scraping & Trust Scoring — Interactive CLI v5
====================================================
- No Gemini key prompt (set it once in scoring/summarizer.py)
- Cards grouped by topic in the dashboard
"""

import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))

from scraper.blog_scraper    import scrape_blog
from scraper.youtube_scraper import scrape_youtube
from scraper.pubmed_scraper  import scrape_pubmed
from scraper.topic_search    import search_topic
from scoring.summarizer      import AISummarizer
from generate_dashboard      import generate_dashboard

R="\033[0m"; BOLD="\033[1m"; GREEN="\033[92m"
CYAN="\033[96m"; YELLOW="\033[93m"; RED="\033[91m"; DIM="\033[2m"
def c(t,col): return f"{col}{t}{R}"

def banner():
    print(c("""
╔══════════════════════════════════════════════════════╗
║       Content Intelligence & Trust Scoring           ║
║            Data Scraping Pipeline v5.0               ║
╚══════════════════════════════════════════════════════╝""", CYAN))

def section(t):
    print(f"\n{c('─'*54,DIM)}\n{c('  '+t,BOLD)}\n{c('─'*54,DIM)}")

def success(m): print(c(f"  ✓ {m}", GREEN))
def warn(m):    print(c(f"  ⚠ {m}", YELLOW))
def error(m):   print(c(f"  ✗ {m}", RED))
def info(m):    print(c(f"    {m}", DIM))


def choose_mode():
    section("Choose Input Mode")
    print(f"""
  {c('1. TOPIC mode', BOLD)}   — Type a topic, we find URLs automatically
                   e.g. "how does machine learning work"
                        "benefits of meditation"
                        "climate change research"

  {c('2. URL mode', BOLD)}     — Paste your own URLs manually
""")
    while True:
        ch = input(c("  Enter 1 or 2: ", BOLD)).strip()
        if ch in ("1","2"): return "topic" if ch=="1" else "url"
        warn("Please enter 1 or 2")


def get_urls_from_topics():
    section("Enter Topics")
    print(f"""
  Type any topic in plain English.
  We'll find: 3 blogs + 2 YouTube videos + 1 PubMed article per topic.
  {c('Press ENTER on an empty line when done.', DIM)}
""")
    topics = []
    while True:
        t = input(c(f"  Topic {len(topics)+1}: ", CYAN)).strip()
        if not t:
            if not topics: warn("Enter at least one topic"); continue
            break
        topics.append(t)
        success(f'Added: "{t}"')

    all_blogs, all_yt, all_pm = [], [], []
    print()
    for topic in topics:
        res = search_topic(topic)
        for url in res.get("blogs",   []): all_blogs.append((url, topic))
        for url in res.get("youtube", []): all_yt.append((url, topic))
        for url in res.get("pubmed",  []): all_pm.append((url, topic))

    def dedup(lst):
        seen, out = set(), []
        for url, label in lst:
            if url not in seen: seen.add(url); out.append((url, label))
        return out

    all_blogs = dedup(all_blogs)
    all_yt    = dedup(all_yt)
    all_pm    = dedup(all_pm)

    print(f"""
  {c('URLs found:', BOLD)}
    Blogs:   {len(all_blogs)}
    YouTube: {len(all_yt)}
    PubMed:  {len(all_pm)}
""")
    for url, label in all_blogs: info(f"[blog]    {url[:65]}  ({label})")
    for url, label in all_yt:    info(f"[youtube] {url[:65]}  ({label})")
    for url, label in all_pm:    info(f"[pubmed]  {url[:65]}  ({label})")

    print(f"""
  {c('ENTER',BOLD)} → scrape all   {c('add',BOLD)} → add more URLs   {c('redo',BOLD)} → start over
""")
    ch = input(c("  Choice: ", BOLD)).strip().lower()
    if ch == "redo": return get_urls_from_topics()
    if ch == "add":
        print(c("\n  Paste extra URLs (ENTER on empty to finish):\n", DIM))
        while True:
            url = input(c("  URL: ", CYAN)).strip()
            if not url: break
            label = input(c("  Topic label for this URL: ", CYAN)).strip() or "Custom"
            if "youtube.com" in url: all_yt.append((url, label))
            elif "pubmed" in url:    all_pm.append((url, label))
            else:                    all_blogs.append((url, label))
            success(f"Added: {url[:60]}")

    return all_blogs, all_yt, all_pm


DEFAULT_BLOGS   = [
    "https://towardsdatascience.com/an-overview-of-the-landscape-of-machine-learning-fd6c9a2a3a13",
    "https://machinelearningmastery.com/what-is-machine-learning/",
    "https://www.healthline.com/nutrition/10-benefits-of-exercise",
]
DEFAULT_YOUTUBE = [
    "https://www.youtube.com/watch?v=aircAruvnKk",
    "https://www.youtube.com/watch?v=ukzFI9rgwfU",
]
DEFAULT_PUBMED  = ["https://pubmed.ncbi.nlm.nih.gov/33390085/"]

def ask_urls(source_type, defaults):
    section(f"Configure {source_type.upper()} sources")
    print(f"\n  Default {source_type} URLs:")
    for i, u in enumerate(defaults, 1): print(f"    {c(str(i),CYAN)}. {u}")
    print(f"""
  {c('ENTER',BOLD)} → use defaults   {c('add',BOLD)} → keep + add more
  {c('replace',BOLD)} → enter your own  {c('skip',BOLD)} → skip {source_type}
""")
    ch = input(c("  Choice: ", BOLD)).strip().lower()
    if ch == "":      return [(u, source_type) for u in defaults]
    if ch == "skip":  warn(f"Skipping {source_type}"); return []
    if ch in ("add","replace"):
        base = [(u, source_type) for u in defaults] if ch=="add" else []
        print(c("\n  Enter URLs (ENTER on empty to finish):\n", DIM))
        custom = []
        while True:
            url = input(c(f"  URL {len(custom)+1}: ", CYAN)).strip()
            if not url: break
            if not url.startswith("http"): warn("Must start with http"); continue
            custom.append((url, source_type)); success(f"Added: {url[:60]}")
        final = base + custom
        if not final: warn("No URLs — using defaults"); return [(u, source_type) for u in defaults]
        return final
    warn("Unrecognised — using defaults"); return [(u, source_type) for u in defaults]

def get_urls_manual():
    return (
        ask_urls("blog",    DEFAULT_BLOGS),
        ask_urls("youtube", DEFAULT_YOUTUBE),
        ask_urls("pubmed",  DEFAULT_PUBMED),
    )


def confirm(blogs, yts, pms):
    section("Ready — Confirm")
    total = len(blogs) + len(yts) + len(pms)
    print(f"""
  {c('Blogs:  ',BOLD)} {len(blogs)}
  {c('YouTube:',BOLD)} {len(yts)}
  {c('PubMed: ',BOLD)} {len(pms)}
  {c('Total:  ',BOLD)} {total} sources
""")
    if total == 0:
        error("Nothing to scrape — run again."); sys.exit(1)
    if input(c("  Start? [Y/n]: ", BOLD)).strip().lower() == "n":
        print(c("\n  Cancelled.\n", YELLOW)); sys.exit(0)


def scrape_all(label, url_label_pairs, scraper_fn):
    if not url_label_pairs: return []
    section(f"Scraping {label}")
    results = []
    for i, (url, topic_label) in enumerate(url_label_pairs, 1):
        print(f"\n  [{i}/{len(url_label_pairs)}] {url[:70]}")
        try:
            data = scraper_fn(url)
            if data and isinstance(data, dict):
                data["topic_label"] = topic_label
                results.append(data)
                success(f"trust={data.get('trust_score','?')}  "
                        f"chunks={len(data.get('content_chunks',[]))}  "
                        f"topic={topic_label}")
        except Exception as e:
            error(f"Failed: {e}")
        time.sleep(1)
    return results

def save_json(data, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    os.system("cls" if os.name=="nt" else "clear")
    banner()
    print(c("\n  Scrape content by topic or URL, score trust,", DIM))
    print(c("  detect bias, and generate a visual dashboard.\n", DIM))
    print(c("  💡 Gemini AI summaries: set your key in scoring/summarizer.py\n", YELLOW))

    mode = choose_mode()
    if mode == "topic":
        blog_pairs, yt_pairs, pm_pairs = get_urls_from_topics()
    else:
        blog_pairs, yt_pairs, pm_pairs = get_urls_manual()

    confirm(blog_pairs, yt_pairs, pm_pairs)

    blog_r = scrape_all("Blogs",   blog_pairs, scrape_blog)
    yt_r   = scrape_all("YouTube", yt_pairs,   scrape_youtube)
    pm_r   = scrape_all("PubMed",  pm_pairs,   scrape_pubmed)
    all_r  = blog_r + yt_r + pm_r

    save_json(blog_r, "output/blogs.json")
    save_json(yt_r,   "output/youtube.json")
    save_json(pm_r,   "output/pubmed.json")
    save_json(all_r,  "output/scraped_data.json")

    section("AI Summarization")
    summarizer = AISummarizer()
    enriched   = summarizer.summarize_all(all_r)
    save_json(enriched, "output/enriched_data.json")

    section("Generating Dashboard")
    dash = os.path.abspath("output/dashboard.html")
    generate_dashboard(enriched, dash)

    print(c("""
╔══════════════════════════════════════════════════════╗
║                   All Done! ✓                        ║
╚══════════════════════════════════════════════════════╝""", GREEN))
    print(f"\n  {c('Sources scraped:', BOLD)} {len(all_r)}")
    print(f"  {c('Dashboard:',BOLD)}       {c('output/dashboard.html', CYAN)}")
    print(c(f"\n  Open: file:///{dash.replace(os.sep,'/')}\n", DIM))

if __name__ == "__main__":
    main()
