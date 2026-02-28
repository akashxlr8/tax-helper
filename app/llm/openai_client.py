"""
OpenAI GPT-4o client implementation.
"""
from __future__ import annotations
from .client import BaseLLMClient, Message, LLMResponse


class OpenAIClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        oai_messages = []
        for m in messages:
            msg: dict = {"role": m.role, "content": m.content or ""}
            if m.tool_calls:
                msg["tool_calls"] = m.tool_calls
            if m.tool_call_id:
                msg["tool_call_id"] = m.tool_call_id
                msg["role"] = "tool"
            oai_messages.append(msg)

        kwargs: dict = {
            "model": self._model,
            "messages": oai_messages,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = [{"type": "function", "function": t} for t in tools]
            kwargs["tool_choice"] = "auto"

        response = self._client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        msg = choice.message

        raw_tool_calls = None
        if msg.tool_calls:
            raw_tool_calls = [
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                }
                for tc in msg.tool_calls
            ]

        return LLMResponse(
            content=msg.content,
            tool_calls=raw_tool_calls,
            finish_reason=choice.finish_reason,
            model=response.model,
            usage={
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
            },
        )

    def get_model_name(self) -> str:
        return self._model
