"""Unit tests for KnowledgeBaseManager."""

import pytest

from app.research.knowledge_base import KnowledgeBaseManager


def test_knowledge_base_search():
    kb = KnowledgeBaseManager()

    art = kb.add_article(
        title="Liquidity Sweep Refinement",
        content_markdown="# Liquidity Sweep Refinement\n\nTesting sweeps...",
        tags=["Liquidity", "Sweep"],
    )

    results = kb.search_articles(query="Sweep")
    assert len(results) >= 1
    assert results[0].article_id == art.article_id
