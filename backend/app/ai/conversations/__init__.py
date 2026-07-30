"""Conversation Engine — session memory, context, history, token management."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)


class Message(BaseModel):
    model_config = ConfigDict(frozen=False)
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: str  # "system" | "user" | "assistant" | "tool"
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)
    tool_call_id: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class Conversation:
    """A single conversation with context management and token budgeting."""

    def __init__(self, conversation_id: str | None = None,
                 max_tokens: int = 8000, max_messages: int = 50) -> None:
        self.id = conversation_id or str(uuid4())
        self.messages: list[Message] = []
        self.metadata: dict[str, Any] = {}
        self.max_tokens = max_tokens
        self.max_messages = max_messages
        self.created_at = datetime.now(timezone.utc)

    def add_user_message(self, content: str) -> Message:
        msg = Message(role="user", content=content)
        self.messages.append(msg)
        self._trim()
        return msg

    def add_assistant_message(self, content: str, **kwargs: Any) -> Message:
        msg = Message(role="assistant", content=content, **kwargs)
        self.messages.append(msg)
        self._trim()
        return msg

    def add_system_message(self, content: str) -> Message:
        msg = Message(role="system", content=content)
        self.messages.append(msg)
        return msg

    def add_tool_message(self, content: str, tool_call_id: str) -> Message:
        msg = Message(role="tool", content=content, tool_call_id=tool_call_id)
        self.messages.append(msg)
        return msg

    def get_messages_for_llm(self) -> list[dict[str, Any]]:
        """Format messages for LLM consumption."""
        result = []
        for msg in self.messages:
            entry: dict[str, Any] = {"role": msg.role, "content": msg.content}
            if msg.tool_call_id:
                entry["tool_call_id"] = msg.tool_call_id
            if msg.tool_calls:
                entry["tool_calls"] = msg.tool_calls
            result.append(entry)
        return result

    def estimate_tokens(self) -> int:
        """Rough token estimate (4 chars ≈ 1 token)."""
        return sum(len(m.content) // 4 for m in self.messages)

    def _trim(self) -> None:
        """Trim conversation to stay within limits."""
        while len(self.messages) > self.max_messages:
            # Remove oldest non-system messages
            for i, msg in enumerate(self.messages):
                if msg.role != "system":
                    self.messages.pop(i)
                    break

    def get_summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "message_count": len(self.messages),
            "estimated_tokens": self.estimate_tokens(),
            "created_at": self.created_at.isoformat(),
        }


class ConversationManager:
    """Manages all active conversations. Independent of LLM."""

    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}

    def get_or_create(self, conversation_id: str | None = None) -> Conversation:
        cid = conversation_id or str(uuid4())
        if cid not in self._conversations:
            self._conversations[cid] = Conversation(conversation_id=cid)
        return self._conversations[cid]

    def get_history(self, conversation_id: str) -> list[dict]:
        conv = self._conversations.get(conversation_id)
        if not conv:
            return []
        return [m.model_dump() for m in conv.messages]

    def list_conversations(self, limit: int = 50) -> list[dict]:
        convs = sorted(
            self._conversations.values(),
            key=lambda c: c.created_at,
            reverse=True,
        )
        return [c.get_summary() for c in convs[:limit]]

    def archive(self, conversation_id: str) -> bool:
        if conversation_id in self._conversations:
            del self._conversations[conversation_id]
            return True
        return False


_manager: ConversationManager | None = None


def get_conversation_manager() -> ConversationManager:
    global _manager
    if _manager is None:
        _manager = ConversationManager()
    return _manager
