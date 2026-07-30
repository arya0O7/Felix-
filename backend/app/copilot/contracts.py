"""Copilot Pydantic contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    model_config = ConfigDict(frozen=True)
    role: str  # "user" | "assistant" | "system"
    content: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    timestamp: datetime | None = None


class ChatRequest(BaseModel):
    model_config = ConfigDict(frozen=True)
    message: str
    conversation_id: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    model_config = ConfigDict(frozen=True)
    message: str
    conversation_id: str
    tool_used: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class ToolCall(BaseModel):
    model_config = ConfigDict(frozen=True)
    tool_name: str
    arguments: dict[str, Any]
    result: Any = None


class ConversationContext(BaseModel):
    model_config = ConfigDict(frozen=True)
    conversation_id: str
    messages: list[ChatMessage] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None
