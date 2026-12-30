"""Two-level semantic relevance engine: Level 1 TF-IDF + Level 2 optional local MiniLM/spaCy."""

import logging
import re
import threading
from dataclasses import dataclass
from typing import Any

import numpy as np
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings

logger = logging.getLogger("ats_saathi.semantic")

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "will", "have",
    "has", "had", "our", "your", "their", "about", "into", "through", "across", "using", "used",
    "work", "working", "team", "teams", "role", "ability", "strong", "good", "excellent",
    "experience", "experienced", "years", "year", "must", "should", "plus", "preferred",
    "required", "requirements", "qualifications", "responsibilities", "skills", "skill", "knowledge",
    "understanding", "familiarity", "exposure", "including", "such", "etc", "both", "more", "most",
    "other", "also", "well", "who", "you", "we", "they", "can", "may", "able", "like", "help",
    "build", "building", "seeking", "looking", "candidate", "company", "position", "job", "title",
    "location", "hybrid", "remote", "degree", "equivalent", "related", "field",
}

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]{1,}")


@dataclass
class SemanticResult:
    """Output of semantic relevance evaluation."""

    similarity_score: float  # 0.0 to 1.0
    tfidf_cosine: float
    embedding_cosine: float | None
    method_used: str  # "tfidf+minilm" | "tfidf_only"
    fallback_reason: str | None
    spacy_used: bool
    matched_keywords: list[str]
    missing_keywords: list[str]
    keyword_coverage_ratio: float


class SemanticEngine:
    """Lazy-loading, memory-guarded semantic similarity engine with guaranteed Level 1 fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Any = None
        self._model_checked = False
        self._model_unavailable_reason: str | None = None
        self._spacy_nlp: Any = None
        self._spacy_checked = False
        self._spacy_unavailable_reason: str | None = None

    def _free_memory_mb(self) -> float:
        try:
            return psutil.virtual_memory().available / (1024 * 1024)
        except Exception:
            return 2048.0

    def _load_embedding_model(self) -> Any:
        settings = get_settings()
        if not settings.enable_semantic_model:
            self._model_unavailable_reason = "Semantic embedding model disabled by configuration."
            return None
        with self._lock:
            if self._model_checked:
                return self._model
            self._model_checked = True
            free_mb = self._free_memory_mb()
            if free_mb < settings.min_free_memory_mb_for_semantic:
                self._model_unavailable_reason = (
                    f"Low available RAM ({int(free_mb)} MB < {settings.min_free_memory_mb_for_semantic} MB threshold); using lightweight TF-IDF fallback."
                )
                return None
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore[import-untyped]

                # Local-only cache preferred to avoid stalling requests when offline.
                self._model = SentenceTransformer(settings.semantic_model_name, device="cpu")
                self._model_unavailable_reason = None
            except ImportError:
                self._model_unavailable_reason = (
                    "sentence-transformers is not installed; using Level 1 TF-IDF + taxonomy matching."
                )
            except Exception as exc:
                self._model_unavailable_reason = (
                    f"Semantic model '{settings.semantic_model_name}' unavailable ({type(exc).__name__}); using Level 1 fallback."
                )
                logger.warning("Semantic model load failed: %s", type(exc).__name__)
            return self._model

    def _load_spacy(self) -> Any:
        settings = get_settings()
        if not settings.enable_spacy:
            self._spacy_unavailable_reason = "spaCy disabled by configuration."
            return None
        with self._lock:
            if self._spacy_checked:
                return self._spacy_nlp
            self._spacy_checked = True
            try:
                import spacy  # type: ignore[import-untyped]

                self._spacy_nlp = spacy.load(settings.spacy_model_name)
                self._spacy_unavailable_reason = None
            except ImportError:
                self._spacy_unavailable_reason = "spaCy is not installed; using regex/rule-based parser."
            except Exception:
                self._spacy_unavailable_reason = (
                    f"spaCy model '{settings.spacy_model_name}' not downloaded; using rule-based NLP."
                )
            return self._spacy_nlp

    def status(self) -> dict[str, Any]:
        """Report availability without forcing heavy downloads."""
        settings = get_settings()
        has_st = False
        has_spacy = False
        try:
            import importlib.util

            has_st = importlib.util.find_spec("sentence_transformers") is not None
            has_spacy = importlib.util.find_spec("spacy") is not None
        except Exception:
            pass
        return {
            "semantic_package_installed": has_st,
            "semantic_model_enabled": settings.enable_semantic_model,
            "semantic_model_loaded": self._model is not None,
            "semantic_model_name": settings.semantic_model_name,
            "semantic_unavailable_reason": self._model_unavailable_reason
            or (None if (has_st and settings.enable_semantic_model) else "Optional package sentence-transformers not installed."),
            "spacy_package_installed": has_spacy,
            "spacy_loaded": self._spacy_nlp is not None,
            "spacy_unavailable_reason": self._spacy_unavailable_reason
            or (None if (has_spacy and settings.enable_spacy) else "Optional package spaCy not installed."),
            "free_memory_mb": round(self._free_memory_mb(), 0),
        }

    def extract_meaningful_keywords(self, text: str, max_terms: int = 30) -> list[str]:
        """Extract domain-relevant unigrams and bigrams from a job description."""
        if not text:
            return []
        try:
            vec = TfidfVectorizer(
                stop_words=list(STOP_WORDS),
                ngram_range=(1, 2),
                token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{2,}\b",
                max_features=200,
            )
            matrix = vec.fit_transform([text])
            scores = matrix.toarray()[0]
            terms = vec.get_feature_names_out()
            ranked = sorted(zip(terms, scores, strict=False), key=lambda x: (-x[1], x[0]))
            selected: list[str] = []
            for term, _score in ranked:
                low = term.lower().strip(".-")
                if len(low) < 3 or low in STOP_WORDS:
                    continue
                if any(part in STOP_WORDS for part in low.split()):
                    continue
                if low not in {s.lower() for s in selected}:
                    selected.append(low)
                if len(selected) >= max_terms:
                    break
            return selected
        except ValueError:
            return []

    def compute(
        self,
        resume_text: str,
        jd_text: str,
        *,
        attempt_level2: bool = False,
    ) -> SemanticResult:
        """Compute deterministic TF-IDF similarity and optional MiniLM cosine similarity."""
        if not resume_text.strip() or not jd_text.strip():
            return SemanticResult(
                similarity_score=0.0,
                tfidf_cosine=0.0,
                embedding_cosine=None,
                method_used="tfidf_only",
                fallback_reason="Empty document content.",
                spacy_used=False,
                matched_keywords=[],
                missing_keywords=[],
                keyword_coverage_ratio=0.0,
            )

        # Level 1: deterministic TF-IDF over word + bigram terms.
        try:
            vectorizer = TfidfVectorizer(
                stop_words=list(STOP_WORDS),
                ngram_range=(1, 2),
                sublinear_tf=True,
                token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{1,}\b",
            )
            tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
            tfidf_sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
            tfidf_sim = float(np.clip(tfidf_sim, 0.0, 1.0))
        except ValueError:
            tfidf_sim = 0.0

        # Keyword coverage based on JD's highest-weight non-stopword terms.
        jd_keywords = self.extract_meaningful_keywords(jd_text, max_terms=28)
        res_low = resume_text.lower()
        res_tokens = set(re.findall(r"[a-z0-9+#.\-]+", res_low))
        matched_kw: list[str] = []
        missing_kw: list[str] = []
        for kw in jd_keywords:
            if " " in kw:
                hit = kw in res_low
            else:
                hit = kw in res_tokens or (len(kw) >= 5 and kw in res_low)
            if hit:
                matched_kw.append(kw)
            else:
                missing_kw.append(kw)
        kw_ratio = len(matched_kw) / max(1, len(jd_keywords))

        # Level 2: optional lazy SentenceTransformer + spaCy (never downloads inside critical path unless installed).
        embedding_sim: float | None = None
        fallback_reason: str | None = None
        spacy_used = False

        if attempt_level2:
            model = self._load_embedding_model()
            if model is not None:
                try:
                    embeddings = model.encode(
                        [resume_text[:3000], jd_text[:3000]],
                        normalize_embeddings=True,
                    )
                    embedding_sim = float(np.clip(np.dot(embeddings[0], embeddings[1]), 0.0, 1.0))
                except Exception as exc:
                    fallback_reason = f"Embedding inference failed ({type(exc).__name__}); using TF-IDF."
            else:
                fallback_reason = self._model_unavailable_reason
            spacy_used = self._load_spacy() is not None
        else:
            status = self.status()
            if not status["semantic_package_installed"]:
                fallback_reason = status["semantic_unavailable_reason"]
            elif not status["semantic_model_enabled"]:
                fallback_reason = "Semantic model disabled; using Level 1 TF-IDF."

        if embedding_sim is not None:
            combined = 0.65 * embedding_sim + 0.35 * tfidf_sim
            method = "tfidf+minilm"
        else:
            # TF-IDF on short technical resumes naturally runs lower than dense embeddings;
            # blend lightly with keyword coverage and calibrate smoothly without inflating.
            combined = min(1.0, (0.72 * min(1.0, tfidf_sim * 1.45)) + (0.28 * kw_ratio))
            method = "tfidf_only"

        return SemanticResult(
            similarity_score=round(float(np.clip(combined, 0.0, 1.0)), 4),
            tfidf_cosine=round(tfidf_sim, 4),
            embedding_cosine=round(embedding_sim, 4) if embedding_sim is not None else None,
            method_used=method,
            fallback_reason=fallback_reason,
            spacy_used=spacy_used,
            matched_keywords=matched_kw,
            missing_keywords=missing_kw,
            keyword_coverage_ratio=round(kw_ratio, 4),
        )


semantic_engine = SemanticEngine()
