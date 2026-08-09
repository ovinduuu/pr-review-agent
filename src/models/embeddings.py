from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_CHUNK_MAX_CHARS = 800
_KNOWLEDGE_BASE_DIR = Path("data/knowledge_base")


class GuidelineIndex:
    """In-memory TF-IDF index over the guideline knowledge base.

    A full vector database is unnecessary at this scale (a handful of short
    guideline documents) — TF-IDF cosine similarity gives relevant, explainable
    matches without a model download or a persistent store to manage.
    """

    def __init__(self) -> None:
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._chunks: list[str] = []

    def load(self, directory: Path) -> int:
        self._chunks = [
            chunk
            for path in sorted(directory.glob("*.md"))
            for chunk in _chunk(path.read_text(encoding="utf-8"))
        ]

        if not self._chunks:
            self._vectorizer = None
            self._matrix = None
            return 0

        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._matrix = self._vectorizer.fit_transform(self._chunks)
        return len(self._chunks)

    def query(self, text: str, n_results: int = 3) -> list[str]:
        if not self._chunks or self._vectorizer is None:
            return []

        query_vector = self._vectorizer.transform([text])
        scores = cosine_similarity(query_vector, self._matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [self._chunks[i] for i in ranked[:n_results] if scores[i] > 0]


def _chunk(text: str, max_chars: int = _CHUNK_MAX_CHARS) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        chunks.append(current)
    return chunks


@lru_cache
def get_guideline_index() -> GuidelineIndex:
    index = GuidelineIndex()
    index.load(_KNOWLEDGE_BASE_DIR)
    return index
