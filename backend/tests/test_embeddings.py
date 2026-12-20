"""Tests for the mock embeddings, which exist only when a test asks for them."""

from __future__ import annotations

import pytest


pytestmark = [pytest.mark.unit]


class TestLLMRouterEmbed:
    @pytest.mark.asyncio
    async def test_mock_embedding_returns_vector(self):
        from shared.ai.llm_router import LLMRouter
        router = LLMRouter(allow_mock=True)
        embedding = router._mock_embedding("test text")
        assert isinstance(embedding, list)
        assert len(embedding) == 384

    @pytest.mark.asyncio
    async def test_mock_embedding_normalized(self):
        from shared.ai.llm_router import LLMRouter
        router = LLMRouter(allow_mock=True)
        embedding = router._mock_embedding("test text")
        magnitude = sum(x * x for x in embedding) ** 0.5
        assert abs(magnitude - 1.0) < 0.01

    @pytest.mark.asyncio
    async def test_mock_embedding_deterministic(self):
        from shared.ai.llm_router import LLMRouter
        router = LLMRouter(allow_mock=True)
        emb1 = router._mock_embedding("python developer")
        emb2 = router._mock_embedding("python developer")
        assert emb1 == emb2

    @pytest.mark.asyncio
    async def test_embed_falls_back_to_mock(self):
        from shared.ai.llm_router import LLMRouter
        router = LLMRouter(openai_api_key="sk-placeholder", allow_mock=True)
        embedding = await router.embed("test text")
        assert isinstance(embedding, list)
        assert len(embedding) == 384

    @pytest.mark.asyncio
    async def test_embed_different_texts(self):
        from shared.ai.llm_router import LLMRouter
        router = LLMRouter(openai_api_key="sk-placeholder", allow_mock=True)
        emb1 = await router.embed("python developer")
        emb2 = await router.embed("java developer")
        assert emb1 != emb2

    @pytest.mark.asyncio
    async def test_no_mock_embedding_unless_asked(self):
        from shared.ai.llm_router import LLMRouter

        with pytest.raises(Exception):
            await LLMRouter(openai_api_key="sk-placeholder", allow_mock=False).embed("test text")
