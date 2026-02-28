"""
Abstract base class for LLM clients.
Allows hot-swapping between OpenAI and Claude via config.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class Message:
    role: str  # 'system', 'user', 'assistant', 'tool'
    content: str
    tool_call_id: str | None = None
    tool_calls: list[dict] | None = None


@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[dict] | None  # list of {id, name, arguments} dicts
    finish_reason: str  # 'stop', 'tool_calls', 'length'
    model: str
    usage: dict  # {input_tokens, output_tokens}


class BaseLLMClient(ABC):
    """Abstract LLM client. Concrete implementations: OpenAIClient, ClaudeClient."""

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        """Send messages and get a response, optionally with tool definitions."""
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        """Return current model identifier string."""
        ...


def get_llm_client(provider: str, api_key: str, model: str | None = None) -> BaseLLMClient:
    """
    Factory function. Returns appropriate LLM client.
    provider: 'openai' or 'claude'
    """
    if provider == "openai":
        from .openai_client import OpenAIClient
        return OpenAIClient(api_key=api_key, model=model or "gpt-4o")
    elif provider in ("claude", "anthropic"):
        from .claude_client import ClaudeClient
        return ClaudeClient(api_key=api_key, model=model or "claude-sonnet-4-5-20251101")
    else:
        raise ValueError(f"Unknown LLM provider: {provider}. Use 'openai' or 'claude'.")
