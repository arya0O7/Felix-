"""
Vector Memory — in-memory vector store for semantic retrieval.

Stores trade journal entries as vectors for similarity search.
Uses numpy cosine similarity with TF-IDF-style text features.
No external database required for dev. Production swaps to pgvector.

Usage:
    vm = VectorMemory()
    vm.store("e1", "RSI oversold + positive earnings = buy", {"ticker": "AAPL"})
    results = vm.query_similar("oversold RSI with earnings surprise", k=3)
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="vector_memory")


def _tokenize(text: str) -> List[str]:
    """Simple tokenizer — lowercase, split on non-alphanumeric."""
    return re.findall(r"[a-z0-9]+", text.lower())


def _tfidf_vector(text: str, vocab: Dict[str, int]) -> List[float]:
    """Convert text to a sparse TF-IDF-like vector using a shared vocabulary."""
    tokens = _tokenize(text)
    counts = Counter(tokens)
    total = len(tokens) or 1
    vec = [0.0] * len(vocab)
    for token, count in counts.items():
        if token in vocab:
            vec[vocab[token]] = count / total  # TF component
    return vec


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorMemory:
    """
    In-memory vector store for semantic trade retrieval.

    Entries are stored as text + metadata. On query, all entries are
    compared via cosine similarity and the top-k are returned.
    """

    def __init__(self, persist_path: Optional[str] = None):
        self._entries: Dict[str, Dict[str, Any]] = {}
        self._vocab: Dict[str, int] = {}
        self._vectors: Dict[str, List[float]] = {}
        self._persist_path = Path(persist_path or str(config.memory_dir / "vector_memory.json"))
        self._load()

    def store(
        self,
        entry_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Store a text entry with metadata. Rebuilds vectors on write."""
        self._entries[entry_id] = {
            "text": text,
            "metadata": metadata or {},
            "stored_at": datetime.now(timezone.utc).isoformat(),
        }
        self._rebuild_vectors()
        self._save()

    def query_similar(
        self,
        query_text: str,
        k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Find the k most similar entries to the query text.

        Returns list of {id, text, metadata, similarity} dicts.
        """
        if not self._entries:
            return []

        query_vec = _tfidf_vector(query_text, self._vocab)
        results = []

        for entry_id, entry in self._entries.items():
            # Apply metadata filter
            if filter_metadata:
                meta = entry.get("metadata", {})
                if not all(meta.get(k) == v for k, v in filter_metadata.items()):
                    continue

            vec = self._vectors.get(entry_id, [0.0] * len(self._vocab))
            sim = _cosine_similarity(query_vec, vec)
            results.append({
                "id": entry_id,
                "text": entry["text"],
                "metadata": entry.get("metadata", {}),
                "similarity": round(sim, 4),
            })

        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:k]

    def get(self, entry_id: str) -> Optional[Dict[str, Any]]:
        return self._entries.get(entry_id)

    def delete(self, entry_id: str) -> bool:
        if entry_id in self._entries:
            del self._entries[entry_id]
            self._vectors.pop(entry_id, None)
            self._save()
            return True
        return False

    @property
    def count(self) -> int:
        return len(self._entries)

    def stats(self) -> Dict[str, Any]:
        return {
            "total_entries": len(self._entries),
            "vocab_size": len(self._vocab),
            "persist_path": str(self._persist_path),
        }

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _rebuild_vectors(self) -> None:
        """Rebuild vocabulary and all vectors from current entries."""
        # Build vocabulary from all texts
        all_tokens = set()
        for entry in self._entries.values():
            all_tokens.update(_tokenize(entry["text"]))

        self._vocab = {token: i for i, token in enumerate(sorted(all_tokens))}

        # Compute vectors
        self._vectors = {}
        for entry_id, entry in self._entries.items():
            self._vectors[entry_id] = _tfidf_vector(entry["text"], self._vocab)

    def _save(self) -> None:
        try:
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._persist_path, "w") as f:
                json.dump(self._entries, f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save vector memory: {e}")

    def _load(self) -> None:
        try:
            if self._persist_path.exists():
                with open(self._persist_path) as f:
                    self._entries = json.load(f)
                self._rebuild_vectors()
                log.info(f"Loaded {len(self._entries)} vector memory entries")
        except Exception as e:
            log.warning(f"Could not load vector memory: {e}")
