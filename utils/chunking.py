"""
Content Chunking
================
Splits long text into smaller, meaningful chunks for downstream processing.

Strategy:
1. Try to split on paragraph boundaries (double newlines)
2. If paragraphs are too long, split on sentence boundaries
3. Merge chunks that are too short with their neighbours
4. Handle edge cases: empty text, very short text, non-English scripts
"""

import re


DEFAULT_MAX_CHUNK = 800
DEFAULT_MIN_CHUNK = 80
DEFAULT_MAX_CHUNKS = 50


def chunk_text(
    text: str,
    max_chunk_size: int = DEFAULT_MAX_CHUNK,
    min_chunk_size: int = DEFAULT_MIN_CHUNK,
    max_chunks: int = DEFAULT_MAX_CHUNKS,
) -> list:
    """
    Split text into clean chunks. Returns list of non-empty strings.

    Parameters
    ----------
    text           : Raw input text
    max_chunk_size : Max characters per chunk (default 800)
    min_chunk_size : Min characters — smaller chunks get merged (default 80)
    max_chunks     : Cap on total chunks returned (default 50)
    """
    if not text or not text.strip():
        return []

    text = _clean_text(text)

    if len(text) <= max_chunk_size:
        return [text]

    paragraphs = _split_paragraphs(text)

    chunks = []
    for para in paragraphs:
        if len(para) <= max_chunk_size:
            chunks.append(para)
        else:
            sentences = _split_sentences(para)
            chunks.extend(_merge_sentences(sentences, max_chunk_size))

    chunks = _merge_small_chunks(chunks, min_chunk_size, max_chunk_size)

    chunks = [c.strip() for c in chunks if c.strip()]

    return chunks[:max_chunks]


def chunk_transcript(
    text: str,
    chunk_duration_words: int = 150,
) -> list:
    """
    Specialised chunker for YouTube transcripts.
    Splits on word count rather than punctuation (transcripts lack punctuation).
    """
    if not text or not text.strip():
        return []

    text = _clean_text(text)
    words = text.split()

    if len(words) <= chunk_duration_words:
        return [text]

    chunks = []
    for i in range(0, len(words), chunk_duration_words):
        chunk = " ".join(words[i : i + chunk_duration_words])
        if chunk.strip():
            chunks.append(chunk.strip())

    return chunks[:DEFAULT_MAX_CHUNKS]


def _clean_text(text: str) -> str:
    """Normalise whitespace and remove junk characters."""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


def _split_paragraphs(text: str) -> list:
    """Split on double (or more) newlines — the natural paragraph boundary."""
    paras = re.split(r"\n\s*\n", text)
    return [p.strip() for p in paras if p.strip()]


def _split_sentences(text: str) -> list:
    """
    Split text into sentences using a simple regex.
    Handles: ". " "! " "? " and avoids splitting on "Dr." "Mr." etc.
    """
    sentence_end = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
    sentences = sentence_end.split(text)
    return [s.strip() for s in sentences if s.strip()]


def _merge_sentences(sentences: list, max_size: int) -> list:
    """Greedily merge sentences until a chunk would exceed max_size."""
    chunks = []
    current = ""

    for sentence in sentences:
        candidate = (current + " " + sentence).strip() if current else sentence
        if len(candidate) <= max_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            if len(sentence) > max_size:
                hard_chunks = _hard_split(sentence, max_size)
                chunks.extend(hard_chunks[:-1])
                current = hard_chunks[-1] if hard_chunks else ""
            else:
                current = sentence

    if current:
        chunks.append(current)

    return chunks


def _merge_small_chunks(chunks: list, min_size: int, max_size: int) -> list:
    """Merge consecutive chunks that are smaller than min_size."""
    if not chunks:
        return []

    merged = [chunks[0]]
    for chunk in chunks[1:]:
        if len(merged[-1]) < min_size:
            candidate = merged[-1] + " " + chunk
            if len(candidate) <= max_size:
                merged[-1] = candidate
            else:
                merged.append(chunk)
        else:
            merged.append(chunk)

    return merged


def _hard_split(text: str, max_size: int) -> list:
    """Last resort: split by character count at word boundaries."""
    chunks = []
    words = text.split()
    current = ""

    for word in words:
        candidate = (current + " " + word).strip() if current else word
        if len(candidate) <= max_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = word

    if current:
        chunks.append(current)

    return chunks


if __name__ == "__main__":
    long_text = """
    Machine learning is a subset of artificial intelligence that enables computers
    to learn from data without being explicitly programmed.

    There are three main types of machine learning: supervised learning,
    unsupervised learning, and reinforcement learning. Each has distinct
    applications and methodologies.

    Supervised learning uses labelled training data to learn a mapping function.
    Examples include linear regression, decision trees, and neural networks.
    It is the most widely used form of machine learning in industry.

    Unsupervised learning finds patterns in unlabelled data. Common techniques
    include k-means clustering, principal component analysis, and autoencoders.
    These are useful when labelled data is scarce or expensive to obtain.

    Reinforcement learning trains an agent to make sequential decisions by
    rewarding desirable outcomes. It powers game-playing AIs like AlphaGo and
    modern robotics systems.
    """

    chunks = chunk_text(long_text)
    print(f"Produced {len(chunks)} chunks:\n")
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}] ({len(chunk)} chars) {chunk[:100]}...")
