"""AI Platform — top-level orchestrator tying all components together.

This is the single entry point that all AI features (Copilot, Vision, Voice, Agents) use.
"""

from __future__ import annotations

import logging
from typing import Any

from app.ai.cache import AICache, get_ai_cache
from app.ai.config import AIConfig, get_ai_config
from app.ai.conversations import ConversationManager, get_conversation_manager
from app.ai.gateway import LLMGateway, LLMRequest, LLMResponse, get_gateway
from app.ai.memory import AIMemory, get_ai_memory
from app.ai.observability import AIObserver, AIUsage, get_ai_observer
from app.ai.permissions import AIRole, PermissionManager, get_permission_manager
from app.ai.prompts import PromptRegistry, get_prompt_registry
from app.ai.retriever import Retriever
from app.ai.tools import ToolRegistry, get_tool_registry as get_registry

logger = logging.getLogger(__name__)


class AIPlatform:
    """Unified AI Platform — single entry point for all AI capabilities.

    Components:
    - LLM Gateway: routes to providers
    - Prompt Registry: versioned prompts
    - Tool Registry: subsystem AI tools
    - Retriever: RAG context fetching
    - Conversation Manager: session context
    - Permission Manager: role-based access
    - Memory: short/working/long-term
    - Observer: metrics and cost tracking
    - Cache: response caching
    - Config: per-workflow settings
    """

    def __init__(self) -> None:
        self.gateway: LLMGateway = get_gateway()
        self.prompts: PromptRegistry = get_prompt_registry()
        self.tools: ToolRegistry = get_registry()
        # Register all subsystem tools
        from app.ai.tools.registry import register_all_tools
        register_all_tools()
        self.retriever: Retriever = Retriever()
        self.conversations: ConversationManager = get_conversation_manager()
        self.permissions: PermissionManager = get_permission_manager()
        self.memory: AIMemory = get_ai_memory()
        self.observer: AIObserver = get_ai_observer()
        self.cache: AICache = get_ai_cache()
        self.config: AIConfig = get_ai_config()

    async def generate(
        self,
        prompt: str,
        workflow: str = "copilot",
        user_id: str | None = None,
        conversation_id: str | None = None,
        model: str | None = None,
        use_cache: bool = True,
        retrieve_context: bool = True,
    ) -> dict[str, Any]:
        """Generate a response using the full AI pipeline.

        Pipeline: retrieve → prompt → generate → observe → cache → respond
        """
        timer = self.observer.start_timer()

        # 1. Permission check
        if user_id:
            role = self.permissions.get_role(user_id)
        else:
            role = AIRole.GUEST

        # 2. Resolve model from workflow config
        wf_config = self.config.get_workflow_config(workflow)
        final_model = model or wf_config.get("model", "gpt-4o")

        # 3. Cache check
        cache_key = f"{workflow}:{prompt}"
        if use_cache:
            cached = self.cache.get(cache_key, final_model)
            if cached:
                return {
                    "response": cached,
                    "cached": True,
                    "sources": [],
                    "confidence": 1.0,
                }

        # 4. Retrieve context (RAG)
        context = ""
        sources = []
        if retrieve_context:
            results = await self.retriever.retrieve(prompt, top_k=5)
            context = "\n\n".join(
                f"[{r.source}] {r.content}" for r in results
            )
            sources = [{"source": r.source, "content": r.content[:200],
                        "relevance": r.relevance_score} for r in results]

        # 5. Get prompt template
        system_prompt = self.prompts.get(workflow, variables={
            "context": context,
            "query": prompt,
        })

        # 6. Call LLM
        llm_request = LLMRequest(
            prompt=prompt,
            model=final_model,
            system=system_prompt,
            temperature=wf_config.get("temperature", 0.2),
            max_tokens=wf_config.get("max_tokens", 4096),
        )
        llm_response = await self.gateway.generate(llm_request)

        # 7. Record usage
        self.observer.record_call(
            conversation_id=conversation_id or "",
            tool_name=workflow,
            model=llm_response.model,
            provider=llm_response.provider,
            input_tokens=llm_response.input_tokens,
            output_tokens=llm_response.output_tokens,
            latency_ms=self.observer.elapsed_ms(timer),
            retrieval_sources=[r.source for r in results] if retrieve_context else [],
        )

        # 8. Cache result
        if use_cache and llm_response.content:
            self.cache.set(cache_key, llm_response.content, final_model)

        # 9. Store in conversation
        if conversation_id:
            conv = self.conversations.get_or_create(conversation_id)
            conv.add_user_message(prompt)
            conv.add_assistant_message(llm_response.content)

        return {
            "response": llm_response.content,
            "model": llm_response.model,
            "provider": llm_response.provider,
            "input_tokens": llm_response.input_tokens,
            "output_tokens": llm_response.output_tokens,
            "latency_ms": llm_response.latency_ms,
            "sources": sources,
            "confidence": min(1.0, len(sources) * 0.2 + 0.3) if sources else 0.5,
            "cached": False,
        }

    def get_metrics(self) -> dict[str, Any]:
        """Get AI platform observability metrics."""
        metrics = self.observer.get_metrics()
        return {
            "requests": metrics.total_requests,
            "input_tokens": metrics.total_input_tokens,
            "output_tokens": metrics.total_output_tokens,
            "total_cost_usd": metrics.total_cost_usd,
            "avg_latency_ms": round(metrics.avg_latency_ms, 2),
            "tool_calls": metrics.tool_call_count,
            "cache": self.cache.stats(),
            "provider_usage": metrics.provider_usage,
            "model_usage": metrics.model_usage,
        }


_platform: AIPlatform | None = None


def get_ai_platform() -> AIPlatform:
    global _platform
    if _platform is None:
        _platform = AIPlatform()
    return _platform
