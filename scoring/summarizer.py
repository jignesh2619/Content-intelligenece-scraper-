"""
AI Summarization Module — Gemini Version
==========================================
HOW TO USE:
  Paste your key below where it says 'paste_your_key_here'

Get a free key at: https://aistudio.google.com/app/apikey
Install:  pip install google-generativeai
"""

import os, re, json, time

GEMINI_API_KEY = "paste_your_key_here"

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


def _extractive_summary(text, n=3):
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    good = [s.strip() for s in sentences if len(s.strip()) > 60]
    return " ".join(good[:n]) if good else text[:500]

def _extractive_claims(text, n=3):
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 40][:n]


class AISummarizer:
    def __init__(self, api_key=None):
        self.api_key = (
            api_key
            or (GEMINI_API_KEY if GEMINI_API_KEY != "paste_your_key_here" else None)
            or os.environ.get("GEMINI_API_KEY", "")
        )
        self.model = None

        if GEMINI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                model_candidates = [
                    "gemini-2.5-flash",
                    "gemini-2.0-flash-lite",
                    "gemini-1.5-flash-latest",
                    "gemini-1.5-flash",
                    "gemini-pro",
                ]
                self.model = None
                for model_name in model_candidates:
                    try:
                        m = genai.GenerativeModel(model_name)
                        m.generate_content("hi", generation_config={"max_output_tokens": 5})
                        self.model = m
                        print(f"[Summarizer] Gemini AI enabled ✓ (model: {model_name})")
                        break
                    except Exception:
                        continue
                if not self.model:
                    print("[Summarizer] No working Gemini model found. Using extractive fallback.")
            except Exception as e:
                print(f"[Summarizer] Gemini init failed: {e}. Using extractive fallback.")
        else:
            if not GEMINI_AVAILABLE:
                print("[Summarizer] Run: pip install google-generativeai")
            else:
                print("[Summarizer] No API key — using extractive fallback.")

    def summarize(self, source):
        content = " ".join(source.get("content_chunks", []))[:3000]
        title = source.get("title", "")
        author = source.get("author", "Unknown")
        source_type = source.get("source_type", "")

        if not content.strip():
            return {**source, "ai_summary": "No content available.",
                    "key_claims": [], "bias_flag": False,
                    "bias_reason": "", "summarizer_used": "none"}

        if self.model:
            return self._gemini_summarize(source, content, title, author, source_type)
        return self._fallback_summarize(source, content)

    def _gemini_summarize(self, source, content, title, author, source_type):
        prompt = f"""You are an expert content analyst for an ethical AI company.
Analyze this {source_type} content and respond ONLY with valid JSON.

Title: {title}
Author: {author}
Content: {content}

Respond with exactly this JSON:
{{
  "summary": "3 clear sentences summarizing the main points",
  "key_claims": ["claim 1", "claim 2", "claim 3"],
  "bias_flag": false,
  "bias_reason": ""
}}

Set bias_flag to true if you detect misleading framing, unsupported medical claims,
or promotional content. Respond ONLY with the JSON. No extra text."""

        try:
            response = self.model.generate_content(prompt)
            raw = re.sub(r"```json|```", "", response.text.strip()).strip()
            result = json.loads(raw)
            time.sleep(0.5)
            return {**source,
                    "ai_summary": result.get("summary", ""),
                    "key_claims": result.get("key_claims", []),
                    "bias_flag": result.get("bias_flag", False),
                    "bias_reason": result.get("bias_reason", ""),
                    "summarizer_used": "gemini"}
        except Exception as e:
            print(f"  [WARN] Gemini error: {e}, using fallback")
            return self._fallback_summarize(source, content)

    def _fallback_summarize(self, source, content):
        bias_flag, bias_reason = self._rule_based_bias(content)
        return {**source,
                "ai_summary": _extractive_summary(content),
                "key_claims": _extractive_claims(content),
                "bias_flag": bias_flag,
                "bias_reason": bias_reason,
                "summarizer_used": "extractive"}

    def _rule_based_bias(self, text):
        text_lower = text.lower()
        patterns = {
            "Unsupported medical claims detected": [r"miracle cure", r"guaranteed to cure"],
            "Promotional content detected": [r"buy now", r"limited time offer"],
            "Sensationalist language": [r"you won'?t believe", r"shocking truth"],
        }
        for reason, pats in patterns.items():
            if any(re.search(p, text_lower) for p in pats):
                return True, reason
        return False, ""

    def summarize_all(self, sources):
        enriched = []
        for i, source in enumerate(sources, 1):
            title = source.get("title", source.get("source_url", ""))[:50]
            print(f"  [{i}/{len(sources)}] {title}...")
            enriched.append(self.summarize(source))
        return enriched
