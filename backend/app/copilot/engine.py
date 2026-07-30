"""Copilot Conversation Engine — routes queries to tools, builds responses."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from app.copilot.contracts import ChatMessage, ChatResponse, ConversationContext
from app.copilot.tools import ALL_TOOLS

logger = logging.getLogger(__name__)


class CopilotEngine:
    """Routes user queries to appropriate tools, builds contextual responses.

    Multi-turn conversation support with context preservation.
    Strictly read-only — never modifies any system.
    """

    def __init__(self) -> None:
        self._tools = {t.name: t for t in [cls() for cls in ALL_TOOLS]}
        self._conversations: dict[str, ConversationContext] = {}

    def _get_tool(self, query: str):
        """Route query to best matching tool based on keyword scoring."""
        best_tool = None
        best_score = 0.0
        for tool in self._tools.values():
            score = tool.can_handle(query)
            if score > best_score:
                best_score = score
                best_tool = tool
        return best_tool

    def _get_or_create_conversation(self, conversation_id: str | None) -> ConversationContext:
        cid = conversation_id or str(uuid4())
        if cid not in self._conversations:
            self._conversations[cid] = ConversationContext(
                conversation_id=cid,
                created_at=datetime.now(timezone.utc),
            )
        return self._conversations[cid]

    def _build_context(self, conv: ConversationContext) -> dict:
        """Build context from conversation history for tool execution."""
        return {
            "conversation_id": conv.conversation_id,
            "history": [m.model_dump() for m in conv.messages[-5:]],  # last 5 messages
        }

    def _generate_suggestions(self, tool_name: str | None, query: str) -> list[str]:
        """Generate follow-up suggestions based on current interaction."""
        suggestions_map = {
            "trade": [
                "Why was this trade rejected?",
                "Show me the decision trace",
                "Compare with similar past trades",
            ],
            "risk": [
                "What is my current risk budget?",
                "Show daily drawdown status",
                "List all rejected trades this week",
            ],
            "market": [
                "What is the current regime?",
                "Show active order blocks",
                "Summarize today's evidence",
            ],
            "portfolio": [
                "What is my current exposure?",
                "How diversified is my portfolio?",
                "Show capital allocation",
            ],
            "research": [
                "What experiments are running?",
                "Show best performing strategies",
                "Compare parameter sets",
            ],
            "system": [
                "Check all service health",
                "What is broker latency?",
                "Show event queue depth",
            ],
            "replay": [
                "Open replay at last trade",
                "Compare this week vs last week",
                "Show market evolution",
            ],
            "audit": [
                "Show decision trace for last trade",
                "Reconstruct today's timeline",
                "What changed in config?",
            ],
            "knowledge": [
                "What connects evidence to decisions?",
                "Find all paths from strategy to execution",
                "Search for correlation patterns",
            ],
            "config": [
                "Show current feature flags",
                "What changed in config recently?",
                "List all active configurations",
            ],
        }
        if tool_name in suggestions_map:
            return suggestions_map[tool_name][:3]

        return [
            "What is the current market structure?",
            "Show me recent trades",
            "Check system health",
        ]

    async def chat(self, request) -> ChatResponse:
        """Process a chat request and return a response."""
        conv = self._get_or_create_conversation(request.conversation_id)

        # Add user message
        user_msg = ChatMessage(
            role="user",
            content=request.message,
            timestamp=datetime.now(timezone.utc),
        )
        conv.messages.append(user_msg)

        # Route to tool
        tool = self._get_tool(request.message)

        if tool and tool.can_handle(request.message) > 0.1:
            ctx = self._build_context(conv)
            result = await tool.execute(request.message, ctx)
            answer = result.get("answer", "No answer available.")
            sources = result.get("sources", [])
            tool_used = tool.name
        else:
            answer = await self._generate_ai_response(request.message, conv)
            sources = []
            tool_used = "ai_llm"

        # Add assistant message
        assistant_msg = ChatMessage(
            role="assistant",
            content=answer,
            sources=sources,
            timestamp=datetime.now(timezone.utc),
        )
        conv.messages.append(assistant_msg)

        # Generate suggestions
        suggestions = self._generate_suggestions(tool_used, request.message)

        return ChatResponse(
            message=answer,
            conversation_id=conv.conversation_id,
            tool_used=tool_used,
            sources=sources,
            suggestions=suggestions,
        )

    async def _generate_ai_response(self, query: str, conv: ConversationContext) -> str:
        """Query LLMGateway (Hermes X Ai) for intelligent multi-turn conversation."""
        try:
            from app.ai.gateway import LLMRequest, get_gateway
            gw = get_gateway()

            history_text = ""
            for m in conv.messages[-6:-1]:
                role_label = "User" if m.role == "user" else "Assistant"
                history_text += f"{role_label}: {m.content}\n"

            system_prompt = (
                "You are Hermes, the ultimate AI Trading Assistant for Hermes X platform. "
                "Provide helpful, concise, analytical answers on trading, market analysis, crypto, forex, and quantitative intelligence."
            )
            full_prompt = f"{history_text}User: {query}\nAssistant:" if history_text else query

            resp = await gw.generate(
                LLMRequest(
                    prompt=full_prompt,
                    system=system_prompt,
                    temperature=0.2,
                    max_tokens=2048,
                )
            )
            if resp.content and not resp.content.startswith("Error:"):
                return resp.content
        except Exception as e:
            logger.warning("Copilot LLM generation error: %s", e)

        return self._generate_default_response(query, conv)

    def _generate_default_response(self, query: str, conv: ConversationContext) -> str:
        """Generate a fallback response when AI provider is unreachable."""
        if len(conv.messages) <= 1:
            return (
                "I'm Hermes, your AI trading assistant. I can help with:\n"
                "• **Trade Intelligence** — why trades were taken or rejected\n"
                "• **Market Structure** — trends, order blocks, evidence\n"
                "• **Portfolio** — exposure, risk, allocation\n"
                "• **Risk** — rejections, drawdown, constraints\n"
                "• **Research** — experiments, strategy performance\n"
                "• **System Health** — latency, uptime, broker status\n"
                "• **Audit** — decision traces, trade stories\n"
                "• **Replay** — historical analysis\n"
                "• **Knowledge Graph** — connected concepts\n\n"
                "What would you like to know?"
            )
        return (
            "I'm not sure how to help with that. Try asking about:\n"
            "trades, market structure, risk, portfolio, research, "
            "system health, audit, replay, or knowledge graph."
        )

    def get_history(self, conversation_id: str) -> list[dict]:
        """Get conversation history."""
        conv = self._conversations.get(conversation_id)
        if not conv:
            return []
        return [m.model_dump() for m in conv.messages]

    def get_tools(self) -> list[dict]:
        """List available tools."""
        return [
            {"name": t.name, "description": t.description, "keywords": t.keywords}
            for t in self._tools.values()
        ]
