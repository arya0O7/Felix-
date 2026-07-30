"""Knowledge Base Manager for Phase 17 AI Research Platform."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.research import KnowledgeArticle

logger = logging.getLogger(__name__)


class KnowledgeBaseManager:
    """Manages searchable research articles, notes, and strategy evolution history."""

    def __init__(self) -> None:
        self._articles: list[KnowledgeArticle] = [
            KnowledgeArticle(
                title="Smart Money Engine v2 Order Block Sensitivity Benchmark",
                category="ResearchNote",
                content_markdown="# Smart Money Engine v2 Benchmark\n\nTesting 1.5x ATR order block width threshold reduced false positive sweeps by 18%.",
                tags=["SmartMoney", "OrderBlock", "Benchmark"],
            )
        ]

    def add_article(
        self, title: str, content_markdown: str, category: str = "ResearchNote", tags: list[str] | None = None, author: str = "QuantTeam"
    ) -> KnowledgeArticle:
        """Add new knowledge base article."""
        article = KnowledgeArticle(
            title=title,
            category=category,
            content_markdown=content_markdown,
            tags=tags or [],
            author=author,
            created_at=clock.now(),
        )
        self._articles.append(article)
        logger.info("Added KnowledgeArticle %s: '%s'", article.article_id, title)
        return article

    def search_articles(self, query: str | None = None, tag: str | None = None) -> list[KnowledgeArticle]:
        """Search knowledge base articles."""
        results = list(self._articles)
        if query:
            q = query.lower()
            results = [a for a in results if q in a.title.lower() or q in a.content_markdown.lower()]
        if tag:
            results = [a for a in results if tag in a.tags]
        return sorted(results, key=lambda a: a.created_at, reverse=True)
