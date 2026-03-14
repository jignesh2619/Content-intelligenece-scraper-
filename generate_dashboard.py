"""
Dashboard Generator v5 — Bigger fonts, stronger contrast, cleaner cards
"""
import json, os, re, math
from datetime import datetime


def generate_dashboard(data: list, output_path: str = "output/dashboard.html"):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    total      = len(data)
    avg_trust  = sum(s.get("trust_score", 0) for s in data) / total if total else 0
    bias_count = sum(1 for s in data if s.get("bias_flag", False))
    chunk_total= sum(len(s.get("content_chunks", [])) for s in data)
    source_types = {}
    for s in data:
        t = s.get("source_type", "unknown")
        source_types[t] = source_types.get(t, 0) + 1
    type_breakdown = " · ".join(f"{v} {k}" for k, v in source_types.items())
    from collections import OrderedDict
    topics_map = OrderedDict()
    for s in data:
        label = s.get("topic_label", "General")
        topics_map.setdefault(label, []).append(s)

    multi_topic = len(topics_map) > 1

    cards_html = ""
    global_index = 0
    for topic_label, sources in topics_map.items():
        if multi_topic:
            source_count = len(sources)
            avg = sum(s.get("trust_score",0) for s in sources) / source_count
            cards_html += f"""
<div class="topic-section" data-topic="{topic_label.upper()}">
  <div class="topic-header">
    <div class="topic-header-left">
      <div class="topic-pill">{topic_label.upper()}</div>
      <div class="topic-meta">{source_count} source{"s" if source_count!=1 else ""} &nbsp;·&nbsp; avg trust <span class="topic-avg">{avg:.2f}</span></div>
    </div>
    <div class="topic-divider"></div>
  </div>
  <div class="topic-cards">
"""
        for s in sources:
            cards_html += _build_card(s, global_index)
            global_index += 1
        if multi_topic:
            cards_html += "  </div>\n</div>\n"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Content Intelligence Dashboard</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,400;0,700;1,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root {{
  --bg:         #0f1117;
  --surface:    #1a1d27;
  --surface2:   #22263a;
  --border:     #2e3348;
  --ink:        #f0f2f8;
  --ink-muted:  #8b95b0;
  --ink-faint:  #4a5170;
  --accent:     #f97316;
  --accent-dim: rgba(249,115,22,0.15);
  --green:      #22c55e;
  --green-dim:  rgba(34,197,94,0.12);
  --red:        #f43f5e;
  --red-dim:    rgba(244,63,94,0.12);
  --blue:       #60a5fa;
  --blue-dim:   rgba(96,165,250,0.12);
  --yellow:     #fbbf24;
  --yellow-dim: rgba(251,191,36,0.12);
  --radius:     12px;
  --radius-sm:  6px;
}}

* {{ margin:0; padding:0; box-sizing:border-box; }}

body {{
  background: var(--bg);
  color: var(--ink);
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  line-height: 1.6;
  min-height: 100vh;
}}

/* ── MASTHEAD ── */
.masthead {{
  background: linear-gradient(135deg, #0f1117 0%, #1a1d27 100%);
  padding: 64px 60px 56px;
  border-bottom: 1px solid var(--border);
  position: relative;
  overflow: hidden;
}}
.masthead::before {{
  content: '';
  position: absolute;
  top: -120px; right: -80px;
  width: 500px; height: 500px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(249,115,22,0.15) 0%, transparent 70%);
}}
.masthead::after {{
  content: '';
  position: absolute;
  bottom: -80px; left: 20%;
  width: 300px; height: 300px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(96,165,250,0.08) 0%, transparent 70%);
}}
.masthead-eyebrow {{
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 3px;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 20px;
}}
.masthead-title {{
  font-family: 'Fraunces', serif;
  font-size: clamp(40px, 5vw, 72px);
  font-weight: 700;
  line-height: 1.05;
  letter-spacing: -2px;
  margin-bottom: 20px;
  color: var(--ink);
}}
.masthead-title em {{ font-style: italic; color: var(--accent); font-weight: 400; }}
.masthead-meta {{ font-size: 15px; color: var(--ink-muted); }}

/* ── STATS ── */
.stats-bar {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}}
.stat-cell {{
  padding: 32px 40px;
  border-right: 1px solid var(--border);
}}
.stat-cell:last-child {{ border-right: none; }}
.stat-num {{
  font-family: 'Fraunces', serif;
  font-size: 52px;
  font-weight: 700;
  line-height: 1;
  margin-bottom: 8px;
  color: var(--ink);
}}
.stat-num.green  {{ color: var(--green); }}
.stat-num.accent {{ color: var(--accent); }}
.stat-label {{
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-muted);
  letter-spacing: 1px;
  text-transform: uppercase;
}}

/* ── EXPLAINER PANEL ── */
.explainer {{ background: var(--surface); border-bottom: 1px solid var(--border); }}
.explainer-toggle {{
  width: 100%;
  background: none;
  border: none;
  padding: 22px 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 15px;
  font-weight: 600;
  color: var(--ink-muted);
  letter-spacing: 0.5px;
  text-align: left;
  transition: background .2s;
}}
.explainer-toggle:hover {{ background: var(--surface2); color: var(--ink); }}
.explainer-toggle .arrow {{ transition: transform .3s; font-size: 20px; }}
.explainer-toggle.open {{ color: var(--ink); }}
.explainer-toggle.open .arrow {{ transform: rotate(180deg); }}
.explainer-body {{ display: none; padding: 0 60px 48px; }}
.explainer-body.open {{ display: block; }}

.formula-box {{
  background: var(--surface2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  padding: 28px 32px;
  margin-bottom: 36px;
  border-radius: var(--radius-sm);
  font-size: 15px;
  line-height: 2.2;
}}
.formula-box .f-title {{ font-size: 12px; letter-spacing: 2px; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 14px; font-weight: 600; }}
.f-accent {{ color: var(--accent); font-weight: 600; }}
.f-green  {{ color: var(--green);  font-weight: 600; }}
.f-note   {{ font-size: 13px; color: var(--ink-muted); margin-top: 8px; }}

.explainer-section-title {{
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin: 36px 0 18px;
  display: flex;
  align-items: center;
  gap: 14px;
}}
.explainer-section-title::after {{ content: ''; flex: 1; height: 1px; background: var(--border); }}

.components-grid {{
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}}
.comp-item {{
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 22px 18px;
  transition: border-color .2s;
}}
.comp-item:hover {{ border-color: var(--accent); }}
.comp-weight {{ font-family: 'Fraunces', serif; font-size: 36px; color: var(--accent); line-height: 1; margin-bottom: 10px; }}
.comp-name   {{ font-size: 13px; font-weight: 700; color: var(--ink); margin-bottom: 8px; }}
.comp-desc   {{ font-size: 13px; color: var(--ink-muted); line-height: 1.6; }}

.sources-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}}
.source-item {{
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 24px;
}}
.source-icon  {{ font-size: 28px; margin-bottom: 12px; }}
.source-name  {{ font-size: 14px; font-weight: 700; color: var(--ink); letter-spacing: 1px; text-transform: uppercase; margin-bottom: 10px; }}
.source-detail {{ font-size: 14px; color: var(--ink-muted); line-height: 1.7; }}
.source-fields {{ margin-top: 14px; display: flex; flex-wrap: wrap; gap: 6px; }}
.source-field {{
  background: var(--bg);
  border: 1px solid var(--border);
  padding: 4px 12px;
  font-size: 12px;
  color: var(--ink-muted);
  border-radius: 100px;
  font-weight: 500;
}}

.abuse-grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}}
.abuse-item {{
  background: var(--red-dim);
  border: 1px solid rgba(244,63,94,0.2);
  border-radius: var(--radius-sm);
  padding: 20px;
}}
.abuse-title {{ font-size: 13px; font-weight: 700; color: var(--red); margin-bottom: 8px; }}
.abuse-desc  {{ font-size: 13px; color: var(--ink-muted); line-height: 1.6; }}

/* ── TOPIC TABS ── */
.topic-tabs {{
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
  padding: 0 60px;
  display: flex;
  align-items: center;
  gap: 4px;
  overflow-x: auto;
  scrollbar-width: none;
}}
.topic-tabs::-webkit-scrollbar {{ display: none; }}
.topic-tab {{
  flex-shrink: 0;
  background: none;
  border: none;
  border-bottom: 3px solid transparent;
  padding: 16px 20px 13px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 700;
  color: var(--ink-muted);
  cursor: pointer;
  transition: color .15s, border-color .15s;
  letter-spacing: 0.3px;
  white-space: nowrap;
}}
.topic-tab:hover {{ color: var(--ink); border-bottom-color: var(--border); }}
.topic-tab.active {{ color: var(--accent); border-bottom-color: var(--accent); }}
.topic-tab .tab-count {{
  display: inline-block;
  background: var(--surface2);
  border-radius: 100px;
  font-size: 11px;
  padding: 1px 7px;
  margin-left: 6px;
  color: var(--ink-muted);
  font-weight: 600;
}}
.topic-tab.active .tab-count {{ background: var(--accent-dim); color: var(--accent); }}

/* ── TOOLBAR ── */
.toolbar {{
  padding: 20px 60px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
  flex-wrap: wrap;
}}
.toolbar-label {{
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-muted);
  margin-right: 4px;
}}
.filter-btn {{
  background: var(--surface2);
  border: 1px solid var(--border);
  padding: 8px 18px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-muted);
  cursor: pointer;
  transition: all .15s;
  border-radius: 100px;
}}
.filter-btn:hover {{ border-color: var(--accent); color: var(--accent); }}
.filter-btn.active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
.search-box {{
  margin-left: auto;
  background: var(--surface2);
  border: 1px solid var(--border);
  padding: 9px 18px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 14px;
  color: var(--ink);
  width: 260px;
  outline: none;
  border-radius: 100px;
  transition: border-color .2s;
}}
.search-box::placeholder {{ color: var(--ink-faint); }}
.search-box:focus {{ border-color: var(--accent); }}

/* ── TOPIC SECTIONS ── */

.topic-section {{ margin-bottom: 56px; }}

.topic-header {{
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
}}
.topic-header-left {{
  display: flex;
  align-items: center;
  gap: 14px;
  flex-shrink: 0;
}}
.topic-pill {{
  background: var(--accent);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  padding: 6px 16px;
  border-radius: 100px;
  white-space: nowrap;
}}
.topic-meta {{
  font-size: 14px;
  color: var(--ink-muted);
  white-space: nowrap;
}}
.topic-avg {{ color: var(--green); font-weight: 700; }}
.topic-divider {{
  flex: 1;
  height: 1px;
  background: var(--border);
}}
.topic-cards {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
  gap: 24px;
}}

/* ── CARDS (no longer need own container padding) ── */
.cards-container {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
  gap: 24px;
}}
.card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  transition: transform .2s, box-shadow .2s, border-color .2s;
  animation: fadeUp .4s ease both;
}}
.card:hover {{
  transform: translateY(-4px);
  box-shadow: 0 20px 60px rgba(0,0,0,0.4);
  border-color: var(--accent);
}}
@keyframes fadeUp {{ from {{ opacity:0; transform:translateY(20px); }} to {{ opacity:1; transform:translateY(0); }} }}

/* Card header */
.card-header {{
  padding: 24px 28px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}}
.card-type {{
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  margin-bottom: 10px;
  display: inline-block;
  padding: 3px 10px;
  border-radius: 100px;
}}
.card-type.blog    {{ background: var(--accent-dim); color: var(--accent); }}
.card-type.youtube {{ background: var(--red-dim);    color: var(--red);    }}
.card-type.pubmed  {{ background: var(--green-dim);  color: var(--green);  }}

.card-title  {{ font-family: 'Fraunces', serif; font-size: 20px; font-weight: 700; line-height: 1.3; color: var(--ink); margin-bottom: 8px; }}
.card-author {{ font-size: 14px; color: var(--ink-muted); font-weight: 500; }}

/* Trust badge */
.trust-badge {{
  flex-shrink: 0;
  width: 68px;
  height: 68px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-family: 'Fraunces', serif;
  font-size: 22px;
  font-weight: 700;
  border: 2px solid;
}}
.trust-badge.high   {{ background: var(--green-dim);  color: var(--green);  border-color: var(--green);  }}
.trust-badge.medium {{ background: var(--yellow-dim); color: var(--yellow); border-color: var(--yellow); }}
.trust-badge.low    {{ background: var(--red-dim);    color: var(--red);    border-color: var(--red);    }}
.trust-badge-label  {{ font-family: 'Plus Jakarta Sans', sans-serif; font-size: 10px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; margin-top: 2px; }}

/* Card body */
.card-body {{ padding: 24px 28px; }}

.trust-bar-row {{
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 20px;
}}
.trust-bar-label {{ font-size: 13px; font-weight: 600; color: var(--ink-muted); white-space: nowrap; }}
.trust-bar-track {{
  flex: 1;
  height: 6px;
  background: var(--surface2);
  border-radius: 3px;
  overflow: hidden;
}}
.trust-bar-fill {{ height: 100%; border-radius: 3px; transition: width 1.2s ease; }}
.trust-bar-fill.high   {{ background: var(--green); }}
.trust-bar-fill.medium {{ background: var(--yellow); }}
.trust-bar-fill.low    {{ background: var(--red); }}
.trust-bar-val {{ font-size: 15px; font-weight: 700; color: var(--ink); white-space: nowrap; }}

/* Score breakdown */
.score-breakdown {{
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 18px 20px;
  margin-bottom: 20px;
}}
.score-breakdown-title {{
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin-bottom: 16px;
}}
.score-row {{
  display: grid;
  grid-template-columns: 1fr 80px auto;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}}
.score-row:last-child {{ margin-bottom: 0; }}
.score-row-label {{ font-size: 13px; color: var(--ink-muted); font-weight: 500; }}
.score-mini-track {{ height: 4px; background: var(--border); border-radius: 2px; overflow: hidden; width: 80px; }}
.score-mini-fill {{ height: 100%; border-radius: 2px; background: var(--green); transition: width 1.2s ease; }}
.score-mini-fill.med {{ background: var(--yellow); }}
.score-mini-fill.low {{ background: var(--red); }}
.score-row-val {{ font-size: 13px; font-weight: 700; color: var(--ink); text-align: right; }}
.score-penalty {{
  font-size: 13px;
  color: var(--red);
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  font-weight: 600;
}}

/* Source meta */
.source-meta-box {{
  background: var(--surface2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 16px 20px;
  margin-bottom: 20px;
}}
.source-meta-title {{
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin-bottom: 12px;
}}
.meta-row {{
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}}
.meta-row:last-child {{ margin-bottom: 0; }}
.meta-key {{ color: var(--ink-muted); font-weight: 500; }}
.meta-val {{ color: var(--ink); font-weight: 600; text-align: right; max-width: 60%; word-break: break-all; }}

/* Summary */
.section-label {{
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin-bottom: 10px;
}}
.summary-text {{
  font-family: 'Fraunces', serif;
  font-size: 16px;
  color: var(--ink);
  line-height: 1.75;
  margin-bottom: 20px;
}}

/* Claims */
.claims {{ margin-bottom: 20px; }}
.claim {{
  display: flex;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 14px;
  color: var(--ink-muted);
  line-height: 1.6;
  font-weight: 500;
}}
.claim-arrow {{ color: var(--accent); flex-shrink: 0; margin-top: 2px; font-weight: 700; }}

/* Tags */
.tags {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px; }}
.tag {{
  background: var(--surface2);
  border: 1px solid var(--border);
  padding: 5px 14px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-muted);
  border-radius: 100px;
  transition: border-color .15s, color .15s;
}}
.tag:hover {{ border-color: var(--accent); color: var(--accent); }}

/* Bias flag */
.bias-flag {{
  background: var(--red-dim);
  border: 1px solid rgba(244,63,94,0.3);
  border-radius: var(--radius-sm);
  padding: 14px 18px;
  margin-bottom: 20px;
  display: flex;
  gap: 12px;
  align-items: flex-start;
}}
.bias-icon {{ color: var(--red); font-size: 18px; flex-shrink: 0; }}
.bias-text {{ font-size: 14px; color: var(--red); line-height: 1.6; font-weight: 500; }}

/* Card footer */
.card-footer {{
  padding: 16px 28px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: var(--surface2);
}}
.card-date {{
  font-size: 13px;
  color: var(--ink-faint);
  font-weight: 500;
}}
.card-link {{
  font-size: 13px;
  font-weight: 700;
  color: var(--accent);
  text-decoration: none;
  letter-spacing: 0.5px;
  transition: opacity .15s;
}}
.card-link:hover {{ opacity: 0.7; }}

/* Empty state */
.empty-state {{ grid-column: 1/-1; text-align: center; padding: 100px 40px; color: var(--ink-muted); }}
.empty-state-title {{ font-family: 'Fraunces', serif; font-size: 32px; margin-bottom: 14px; color: var(--ink); }}

/* Footer */
.page-footer {{
  padding: 32px 60px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  color: var(--ink-muted);
  font-weight: 500;
}}

@media (max-width: 768px) {{
  .masthead, .toolbar, .cards-container, .page-footer {{ padding-left: 24px; padding-right: 24px; }}
  .explainer-toggle {{ padding: 22px 24px; }}
  .explainer-body {{ padding: 0 24px 40px; }}
  .stats-bar {{ grid-template-columns: 1fr 1fr; }}
  .components-grid {{ grid-template-columns: 1fr 1fr; }}
  .sources-grid {{ grid-template-columns: 1fr; }}
  .abuse-grid {{ grid-template-columns: 1fr 1fr; }}
  .cards-container {{ grid-template-columns: 1fr; }}
  .page-footer {{ flex-direction: column; gap: 8px; }}
}}
</style>
</head>
<body>

<div class="masthead">
  <div class="masthead-eyebrow">Content Intelligence System</div>
  <h1 class="masthead-title">Source Trust<br><em>Analysis Dashboard</em></h1>
  <div class="masthead-meta">Generated {datetime.now().strftime("%B %d, %Y at %H:%M")} &nbsp;·&nbsp; {type_breakdown}</div>
</div>

<div class="stats-bar">
  <div class="stat-cell"><div class="stat-num">{total}</div><div class="stat-label">Sources Analysed</div></div>
  <div class="stat-cell"><div class="stat-num green">{avg_trust:.2f}</div><div class="stat-label">Avg Trust Score</div></div>
  <div class="stat-cell"><div class="stat-num accent">{bias_count}</div><div class="stat-label">Bias Flags Raised</div></div>
  <div class="stat-cell"><div class="stat-num">{chunk_total}</div><div class="stat-label">Content Chunks</div></div>
</div>

<!-- EXPLAINER -->
<div class="explainer">
  <button class="explainer-toggle" onclick="toggleExplainer(this)">
    <span>📐 &nbsp; How the Trust Score is Calculated — click to expand</span>
    <span class="arrow">▾</span>
  </button>
  <div class="explainer-body">

    <div class="formula-box">
      <div class="f-title">Trust Score Formula</div>
      <span class="f-green">Trust Score</span> = &nbsp;
      (<span class="f-accent">Author Credibility</span> &times; 0.25) +
      (<span class="f-accent">Citation Score</span> &times; 0.20) +
      (<span class="f-accent">Domain Authority</span> &times; 0.20) +
      (<span class="f-accent">Recency</span> &times; 0.20) +
      (<span class="f-accent">Disclaimer</span> &times; 0.15)
      &minus; <span style="color:var(--red)">Abuse Penalties</span>
      <div class="f-note">Final score clamped to [0.0 – 1.0] &nbsp;·&nbsp; PubMed articles have a minimum floor of 0.50 (peer-reviewed)</div>
    </div>

    <div class="explainer-section-title">Score Components — What Each Factor Measures</div>
    <div class="components-grid">
      <div class="comp-item"><div class="comp-weight">25%</div><div class="comp-name">Author Credibility</div><div class="comp-desc">Detects credentials (PhD, MD, Dr., Prof.). Cross-checks YouTube channels against a curated trusted list. Missing authors get penalised. Multiple authors boost the score.</div></div>
      <div class="comp-item"><div class="comp-weight">20%</div><div class="comp-name">Citation Score</div><div class="comp-desc">Log-scaled outbound links for blogs. In-citation count from PubMed's elink API for academic articles. Peer-reviewed sources automatically score 1.0.</div></div>
      <div class="comp-item"><div class="comp-weight">20%</div><div class="comp-name">Domain Authority</div><div class="comp-desc">Checked against a curated list of high-authority domains (NIH, Nature, IEEE, Reuters, etc.). TLDs like .gov and .edu receive a boost. YouTube uses view count as proxy.</div></div>
      <div class="comp-item"><div class="comp-weight">20%</div><div class="comp-name">Recency</div><div class="comp-desc">Age-based decay. Medical content decays faster than general content. Missing publish dates receive a score of 0.30 — unverifiable recency is always penalised.</div></div>
      <div class="comp-item"><div class="comp-weight">15%</div><div class="comp-name">Disclaimer</div><div class="comp-desc">Health content without a medical disclaimer scores 0.20. Non-health content scores 0.80 by default. Peer-reviewed articles auto-score 1.0 — no disclaimer needed.</div></div>
    </div>

    <div class="explainer-section-title">Data Sources Used Per Platform</div>
    <div class="sources-grid">
      <div class="source-item">
        <div class="source-icon">📝</div>
        <div class="source-name">Blog Posts</div>
        <div class="source-detail">Scraped via BeautifulSoup. Metadata extracted from JSON-LD structured data, OpenGraph meta tags, and CSS selectors — tried in priority order for maximum reliability.</div>
        <div class="source-fields"><span class="source-field">JSON-LD</span><span class="source-field">og:meta tags</span><span class="source-field">.author class</span><span class="source-field">&lt;time&gt; element</span><span class="source-field">Outbound links</span></div>
      </div>
      <div class="source-item">
        <div class="source-icon">▶</div>
        <div class="source-name">YouTube Videos</div>
        <div class="source-detail">oEmbed API for title and channel name. Page HTML parsing via regex on ytInitialData for publish date and view count. youtube-transcript-api for full transcripts.</div>
        <div class="source-fields"><span class="source-field">oEmbed API</span><span class="source-field">ytInitialData</span><span class="source-field">Transcript API</span><span class="source-field">View count</span></div>
      </div>
      <div class="source-item">
        <div class="source-icon">🔬</div>
        <div class="source-name">PubMed Articles</div>
        <div class="source-detail">NCBI E-utilities API — completely free, no API key needed. Uses three endpoints: esummary for metadata, efetch for full abstract, elink for in-citation count.</div>
        <div class="source-fields"><span class="source-field">esummary API</span><span class="source-field">efetch API</span><span class="source-field">elink citations</span><span class="source-field">Peer-review flag</span></div>
      </div>
    </div>

    <div class="explainer-section-title">Abuse Prevention — How Manipulation is Caught</div>
    <div class="abuse-grid">
      <div class="abuse-item"><div class="abuse-title">⚠ Keyword Stuffing</div><div class="abuse-desc">Any single word exceeding 5% of total word count triggers −0.15. Catches SEO spam blogs that repeat keywords unnaturally.</div></div>
      <div class="abuse-item"><div class="abuse-title">⚠ Clickbait Language</div><div class="abuse-desc">"Miracle cure", "you won't believe", "shocking truth" and similar patterns each trigger −0.20. Targets sensationalist content.</div></div>
      <div class="abuse-item"><div class="abuse-title">⚠ Missing Author</div><div class="abuse-desc">Non-YouTube sources without an identified author receive −0.10. Anonymous health content receives additional penalties on top.</div></div>
      <div class="abuse-item"><div class="abuse-title">⚠ Medical + Low Domain</div><div class="abuse-desc">Low-authority domain making medical claims without a disclaimer → −0.25. This is the highest-risk misinformation pattern.</div></div>
    </div>

  </div>
</div>

<!-- TOPIC TABS (injected by JS from sections) -->
<div class="topic-tabs" id="topicTabs"></div>

<!-- TOOLBAR -->
<div class="toolbar">
  <span class="toolbar-label">Filter:</span>
  <button class="filter-btn active" onclick="filterCards('all',this)">All</button>
  <button class="filter-btn" onclick="filterCards('blog',this)">Blog</button>
  <button class="filter-btn" onclick="filterCards('youtube',this)">YouTube</button>
  <button class="filter-btn" onclick="filterCards('pubmed',this)">PubMed</button>
  <button class="filter-btn" onclick="filterCards('bias',this)">⚠ Bias Flagged</button>
  <input class="search-box" type="text" placeholder="🔍  Search titles, authors, tags..." oninput="searchCards(this.value)">
</div>

<!-- CARDS -->
<div id="cardsGrid">
  {cards_html}
  <div class="empty-state" id="emptyState" style="display:none">
    <div class="empty-state-title">No results found</div>
    <div>Try adjusting your search or filter</div>
  </div>
</div>

<div class="page-footer">
  <span>Data Scraping &amp; Trust Scoring — Content Intelligence System</span>
  <span>Built with Python · BeautifulSoup · NCBI API · Gemini AI</span>
</div>

<script>
// ── Topic tabs ──────────────────────────────────────────────────────────────
function buildTopicTabs() {{
  const tabs = document.getElementById('topicTabs');
  const sections = document.querySelectorAll('.topic-section');
  if (sections.length <= 1) {{ tabs.style.display = 'none'; return; }}

  // All tab
  const allBtn = document.createElement('button');
  allBtn.className = 'topic-tab active';
  const totalCards = document.querySelectorAll('.card').length;
  allBtn.innerHTML = `All <span class="tab-count">${{totalCards}}</span>`;
  allBtn.onclick = () => scrollToTopic(null, allBtn);
  tabs.appendChild(allBtn);

  sections.forEach(sec => {{
    const label = sec.dataset.topic;
    const count = sec.querySelectorAll('.card').length;
    const btn = document.createElement('button');
    btn.className = 'topic-tab';
    btn.innerHTML = `${{label}} <span class="tab-count">${{count}}</span>`;
    btn.onclick = () => scrollToTopic(sec, btn);
    tabs.appendChild(btn);
  }});
}}

function scrollToTopic(section, btn) {{
  document.querySelectorAll('.topic-tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  if (section) {{
    const offset = document.querySelector('.topic-tabs').offsetHeight
                 + document.querySelector('.toolbar').offsetHeight + 16;
    const top = section.getBoundingClientRect().top + window.scrollY - offset;
    window.scrollTo({{ top, behavior: 'smooth' }});
  }} else {{
    window.scrollTo({{ top: 0, behavior: 'smooth' }});
  }}
}}

// Update active tab on scroll
function updateActiveTabOnScroll() {{
  const sections = document.querySelectorAll('.topic-section');
  if (!sections.length) return;
  const offset = (document.querySelector('.topic-tabs')?.offsetHeight || 0)
               + (document.querySelector('.toolbar')?.offsetHeight || 0) + 40;
  let current = null;
  sections.forEach(sec => {{
    if (sec.getBoundingClientRect().top <= offset) current = sec;
  }});
  document.querySelectorAll('.topic-tab').forEach((tab, i) => {{
    tab.classList.toggle('active', i === 0 ? !current : tab.textContent.startsWith(current?.dataset.topic || '___'));
  }});
}}

// ── Source type filter ───────────────────────────────────────────────────────
function toggleExplainer(btn) {{
  btn.classList.toggle('open');
  btn.nextElementSibling.classList.toggle('open');
}}
function filterCards(type, btn) {{
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  window._filter = type; applyFilters();
}}
function searchCards(q) {{ window._query = q.toLowerCase(); applyFilters(); }}
function applyFilters() {{
  const type = window._filter || 'all', query = window._query || '';
  let totalVisible = 0;
  document.querySelectorAll('.card').forEach(card => {{
    const ok = (type==='all' || card.dataset.type===type || (type==='bias' && card.dataset.bias==='true'))
             && (!query || (card.dataset.search||'').includes(query));
    card.style.display = ok ? '' : 'none';
    if (ok) totalVisible++;
  }});
  document.querySelectorAll('.topic-section').forEach(sec => {{
    const visible = [...sec.querySelectorAll('.card')].some(c => c.style.display !== 'none');
    sec.style.display = visible ? '' : 'none';
  }});
  document.getElementById('emptyState').style.display = totalVisible===0 ? '' : 'none';
}}
window._filter='all'; window._query='';

window.addEventListener('load', () => {{
  buildTopicTabs();
  setTimeout(() => {{
    document.querySelectorAll('[data-width]').forEach(el => {{
      el.style.width = el.dataset.width + '%';
    }});
  }}, 200);
}});
window.addEventListener('scroll', updateActiveTabOnScroll, {{ passive: true }});
</script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  ✓ Dashboard saved → {output_path}")
    return output_path


def _tc(score):
    return "high" if score >= 0.70 else ("medium" if score >= 0.45 else "low")

def _build_card(source: dict, index: int) -> str:
    trust       = source.get("trust_score", 0)
    trust_pct   = int(trust * 100)
    tc          = _tc(trust)
    trust_label = {"high":"HIGH","medium":"MED","low":"LOW"}[tc]
    source_type = source.get("source_type", "unknown")
    title       = source.get("title", source.get("source_url","Untitled"))[:80]
    author      = source.get("author","Unknown")
    date        = source.get("published_date","Unknown")
    url         = source.get("source_url","#")
    tags        = source.get("topic_tags",[])[:5]
    summary     = source.get("ai_summary","")
    claims      = source.get("key_claims",[])[:3]
    bias_flag   = source.get("bias_flag", False)
    bias_reason = source.get("bias_reason","")
    summarizer  = source.get("summarizer_used","extractive")
    lang        = source.get("language","en")
    region      = source.get("region","Unknown")
    chunks      = len(source.get("content_chunks",[]))
    citations   = source.get("citation_count", None)
    journal     = source.get("journal","")
    transcript  = source.get("transcript_available", None)

    def approx_author(a, st):
        if not a or a.strip().lower() in ("unknown",""): return 0.20
        if st == "youtube":
            trusted = {"3blue1brown","statquest","andrej karpathy","google","deepmind","mit","stanford","sentdex","lex fridman"}
            return 0.90 if any(t in a.lower() for t in trusted) else 0.55
        return 0.90 if re.search(r"\b(md|phd|dr\.?|prof)\b", a.lower()) else 0.55

    def approx_recency(d, st):
        if not d or d in ("Unknown",""): return 0.30
        m = re.search(r"(\d{4})", str(d))
        if not m: return 0.30
        age = max(0, datetime.now().year - int(m.group(1)))
        return max(0.50, 1.0 - age*0.025) if st=="pubmed" else max(0.10, 1.0 - age*0.07)

    def approx_domain(u, st, vc=0):
        if st == "pubmed": return 1.0
        hi = {"towardsdatascience.com","machinelearningmastery.com","nature.com","nih.gov",
              "pubmed.ncbi.nlm.nih.gov","arxiv.org","mayoclinic.org","healthline.com",
              "bbc.com","reuters.com","who.int","distill.pub","harvard.edu","mit.edu"}
        m2 = re.search(r"https?://(?:www\.)?([^/]+)", u)
        dom = m2.group(1).lower() if m2 else ""
        if st == "youtube": return min(1.0, 0.30 + (math.log10(max(1,vc)+1)/math.log10(10_000_001))*0.70)
        if dom in hi: return 0.95
        if dom.endswith((".edu",".gov")): return 0.85
        return 0.45

    def approx_cit(cit, st, peer):
        if peer: return 1.0
        if cit <= 0: return 0.10
        if st == "pubmed": return min(1.0, math.log10(cit+1)/math.log10(501))
        return min(1.0, math.log10(cit+1)/math.log10(21))

    is_peer   = source_type == "pubmed"
    cit_count = citations or 0
    vc        = source.get("view_count",0) or 0

    comps = [
        ("Author Credibility", "×0.25", approx_author(author, source_type)),
        ("Citation Score",     "×0.20", approx_cit(cit_count, source_type, is_peer)),
        ("Domain Authority",   "×0.20", approx_domain(url, source_type, vc)),
        ("Recency",            "×0.20", approx_recency(date, source_type)),
        ("Disclaimer",         "×0.15", 1.0 if is_peer else 0.80),
    ]

    def sc(v): return "low" if v<0.45 else ("med" if v<0.70 else "")

    breakdown_rows = "".join(f"""
      <div class="score-row">
        <span class="score-row-label">{label} <span style="color:var(--ink-faint);font-size:12px">{weight}</span></span>
        <div class="score-mini-track"><div class="score-mini-fill {sc(val)}" data-width="{int(val*100)}" style="width:0%"></div></div>
        <span class="score-row-val">{val:.2f}</span>
      </div>""" for label, weight, val in comps)

    breakdown_html = f"""
    <div class="score-breakdown">
      <div class="score-breakdown-title">Score Breakdown</div>
      {breakdown_rows}
      <div class="score-penalty">Final score: {trust:.3f} &nbsp;(after abuse penalties)</div>
    </div>"""

    meta_rows = [("Language", lang), ("Region", region), ("Content Chunks", str(chunks))]
    if citations is not None: meta_rows.append(("PubMed Citations", str(citations)))
    if journal:               meta_rows.append(("Journal", journal[:40]))
    if transcript is not None: meta_rows.append(("Transcript", "✓ Available" if transcript else "Not available"))
    meta_rows.append(("Summarizer", "Gemini AI" if summarizer=="gemini" else "Extractive"))

    meta_html = f"""
    <div class="source-meta-box">
      <div class="source-meta-title">Source Metadata</div>
      {"".join(f'<div class="meta-row"><span class="meta-key">{k}</span><span class="meta-val">{v}</span></div>' for k,v in meta_rows)}
    </div>"""

    bias_html = f"""
    <div class="bias-flag">
      <span class="bias-icon">⚠</span>
      <span class="bias-text">{bias_reason or "Potential bias detected in content"}</span>
    </div>""" if bias_flag else ""

    summary_html = f"""
    <div class="section-label">{"AI Summary (Gemini)" if summarizer=="gemini" else "Summary"}</div>
    <div class="summary-text">{summary[:450]}</div>""" if summary else ""

    claims_html = ""
    if claims:
        claims_html = '<div class="section-label">Key Claims</div><div class="claims">'
        claims_html += "".join(f'<div class="claim"><span class="claim-arrow">→</span>{c[:140]}{"..." if len(c)>140 else ""}</div>' for c in claims)
        claims_html += "</div>"

    tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags)
    search    = f"{title} {author} {' '.join(tags)} {source_type}".lower()

    return f"""
<div class="card" data-type="{source_type}" data-bias="{str(bias_flag).lower()}"
     data-search="{search}" style="animation-delay:{index*0.07:.2f}s">
  <div class="card-header">
    <div style="flex:1;min-width:0">
      <span class="card-type {source_type}">{source_type.upper()}</span>
      <div class="card-title">{title}</div>
      <div class="card-author">by {author}</div>
    </div>
    <div class="trust-badge {tc}">
      <span>{trust:.2f}</span>
      <span class="trust-badge-label">{trust_label}</span>
    </div>
  </div>
  <div class="card-body">
    <div class="trust-bar-row">
      <span class="trust-bar-label">Trust Score</span>
      <div class="trust-bar-track">
        <div class="trust-bar-fill {tc}" data-width="{trust_pct}" style="width:0%"></div>
      </div>
      <span class="trust-bar-val">{trust_pct}%</span>
    </div>
    {breakdown_html}
    {meta_html}
    {bias_html}
    {summary_html}
    {claims_html}
    <div class="tags">{tags_html}</div>
  </div>
  <div class="card-footer">
    <span class="card-date">Published: {date}</span>
    <a href="{url}" target="_blank" class="card-link">View Source →</a>
  </div>
</div>"""


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "output/scraped_data.json"
    if not os.path.exists(path):
        print(f"File not found: {path}. Run main.py first.")
        exit(1)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    generate_dashboard(data)
