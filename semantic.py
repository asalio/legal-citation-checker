"""
AI matching of a claim against the OFFICIAL TEXT of every article (no hand-written keywords).

Backends, tried in this order:
  1. "embeddings": a multilingual sentence-embedding model that understands meaning in
     English and Portuguese (paraphrase-multilingual-MiniLM-L12-v2). Downloaded once
     (~470 MB) on first use, then runs offline on your computer. The model reads at most
     ~128 words at a time, so each article is split into passages (title + paragraph-sized
     chunks) and an article's score is its best-matching passage.
  2. "tfidf": statistical word matching against the official text (scikit-learn), used if the
     model cannot be loaded. Works offline, but only matches the corpus language.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Minimum best score for a claim to be judged at all (below: "check manually").
FLOOR = {"embeddings": 0.30, "tfidf": 0.06}
CHUNK_CHARS = 500   # roughly 80-100 words: inside the embedding model's input limit


def passages(title: str, text: str) -> list[str]:
    """Title, then the article text cut at paragraph/sentence boundaries into ~CHUNK_CHARS pieces.
    Every piece is prefixed with the title so it keeps its subject."""
    out, cur = [title], ""
    for piece in re.split(r"(?<=[.;:])\s+|\n+", text):
        piece = piece.strip()
        if not piece:
            continue
        if cur and len(cur) + len(piece) > CHUNK_CHARS:
            out.append(f"{title}. {cur}"); cur = ""
        cur = f"{cur} {piece}".strip()
    if cur:
        out.append(f"{title}. {cur}")
    return out


def available() -> list[tuple[str, str]]:
    """(law, lang) pairs for which an official-text corpus has been built."""
    out = []
    for p in sorted(DATA.glob("corpus_*_*.json")):
        law, lang = p.stem[len("corpus_"):].rsplit("_", 1)
        out.append((law, lang))
    return out


def load_corpus(law: str = "ai_act", lang: str = "en") -> dict | None:
    p = DATA / f"corpus_{law}_{lang}.json"
    if not p.exists():
        return None
    c = json.loads(p.read_text(encoding="utf-8"))
    c["articles"] = {int(k): v for k, v in c["articles"].items()}
    return c


class Matcher:
    def __init__(self, corpus: dict, backend: str = "auto"):
        self.corpus = corpus
        self.ids = sorted(corpus["articles"])
        # Title is repeated so it weighs more than one sentence of body text.
        self.docs = [f"{corpus['articles'][n]['title']}. {corpus['articles'][n]['title']}. "
                     f"{corpus['articles'][n]['text'][:4000]}" for n in self.ids]
        self.backend = None
        if backend in ("auto", "embeddings"):
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(MODEL)
                self._owner, chunks = [], []
                for i, n in enumerate(self.ids):
                    a = corpus["articles"][n]
                    for p in passages(a["title"], a["text"]):
                        self._owner.append(i); chunks.append(p)
                self._emb = self._model.encode(chunks, normalize_embeddings=True, show_progress_bar=False)
                self.backend = "embeddings"
            except Exception as e:  # model not installed or not downloadable
                if backend == "embeddings":
                    raise
                self._why = repr(e)
        if self.backend is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self._vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=1, strip_accents="unicode")
            self._mat = self._vec.fit_transform(self.docs)
            self.backend = "tfidf"
        self.floor = FLOOR[self.backend]

    def scores(self, claim: str) -> dict[int, float]:
        if self.backend == "embeddings":
            q = self._model.encode([claim], normalize_embeddings=True, show_progress_bar=False)[0]
            chunk_sims = self._emb @ q
            sims = [-1.0] * len(self.ids)
            for i, v in zip(self._owner, chunk_sims):   # article score = its best passage
                sims[i] = max(sims[i], float(v))
        else:
            from sklearn.metrics.pairwise import cosine_similarity
            sims = cosine_similarity(self._vec.transform([claim]), self._mat)[0]
        return {n: float(s) for n, s in zip(self.ids, sims)}

    def best_passage(self, claim: str, n: int, max_chars: int = 320) -> str | None:
        """The passage of Article n's official text closest to the claim: a candidate exact quotation."""
        a = self.corpus["articles"].get(n)
        if not a:
            return None
        ps = [p for p in passages(a["title"], a["text"])[1:] if len(p) - len(a["title"]) > 40] or [a["title"]]
        if self.backend == "embeddings":
            e = self._model.encode([claim] + ps, normalize_embeddings=True, show_progress_bar=False)
            sims = e[1:] @ e[0]
        else:
            from sklearn.metrics.pairwise import cosine_similarity
            sims = cosine_similarity(self._vec.transform([claim]), self._vec.transform(ps))[0]
        best = ps[int(max(range(len(ps)), key=lambda i: sims[i]))]
        best = best[len(a["title"]) + 2:] if best.startswith(a["title"] + ". ") else best
        return best if len(best) <= max_chars else best[:max_chars].rsplit(" ", 1)[0] + " …"

    def article(self, n: int) -> dict | None:
        return self.corpus["articles"].get(n)
