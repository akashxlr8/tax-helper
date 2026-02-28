"""
Anthropic Claude client implementation.
"""
from __future__ import annotations
from .client import BaseLLMClient, Message, LLMResponse


class ClaudeClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20251101"):
        try:
            import anthropic
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        # Claude separates system message from conversation
        system_content = ""
        anthropic_messages = []

        for m in messages:
            if m.role == "system":
                system_content = m.content or ""
                continue

            if m.role == "tool":
                # Tool result message
                anthropic_messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": m.tool_call_id,
                            "content": m.content or "",
                        }
                    ],
                })
            elif m.tool_calls:
                # Assistant message with tool use
                content_blocks = []
                if m.content:
                    content_blocks.append({"type": "text", "text": m.content})
                for tc in m.tool_calls:
                    import json
                    content_blocks.append({
                        "type": "tool_use",
                        "id": tc["id"],
                        "name": tc["name"],
                        "input": json.loads(tc["arguments"])
                        if isinstance(tc["arguments"], str) else tc["arguments"],
                    })
                anthropic_messages.append({"role": "assistant", "content": content_blocks})
            else:
                anthropic_messages.append({"role": m.role, "content": m.content or ""})

        kwargs: dict = {
            "model": self._model,
            "max_tokens": max_tokens,
            "messages": anthropic_messages,
        }
        if system_content:
            kwargs["system"] = system_content

        if tools:
            kwargs["tools"] = [
                {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "input_schema": t.get("parameters", {"type": "object", "properties": {}}),
                }
                for t in tools
            ]

        import anthropic as _anthropic
        response = self._client.messages.create(**kwargs)

        content_text = None
        raw_tool_calls = None
        import json

        for block in response.content:
            if block.type == "text":
                content_text = block.text
            elif block.type == "tool_use":
                if raw_tool_calls is None:
                    raw_tool_calls = []
                raw_tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": json.dumps(block.input),
                })

        finish_reason = "stop"
        if response.stop_reason == "tool_use":
            finish_reason = "tool_calls"
        elif response.stop_reason == "max_tokens":
            finish_reason = "length"

        return LLMResponse(
            content=content_text,
            tool_calls=raw_tool_calls,
            finish_reason=finish_reason,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def get_model_name(self) -> str:
        return self._model
