from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any

import anthropic


class BaseAgent(ABC):
    MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
    MAX_TOKENS = 8192
    MAX_TOOL_ITERATIONS = 10

    def __init__(self) -> None:
        self.client = anthropic.AsyncAnthropic()
        self._iteration_count = 0

    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    @property
    @abstractmethod
    def tools(self) -> list[dict]: ...

    @abstractmethod
    def _handle_tool_call(self, tool_name: str, tool_input: dict[str, Any], context: dict) -> Any: ...

    async def run(self, user_message: str, context: dict | None = None) -> dict[str, Any]:
        context = context or {}
        self._iteration_count = 0
        messages: list[dict] = [{"role": "user", "content": user_message}]

        while self._iteration_count < self.MAX_TOOL_ITERATIONS:
            self._iteration_count += 1

            response = await self.client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                system=[
                    {
                        "type": "text",
                        "text": self.system_prompt,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                tools=self.tools,
                messages=messages,
            )

            assistant_message: list[dict] = []
            tool_results: list[dict] = []
            final_result: dict | None = None

            for block in response.content:
                if block.type == "text":
                    assistant_message.append({"type": "text", "text": block.text})
                elif block.type == "tool_use":
                    assistant_message.append(
                        {
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        }
                    )
                    result = self._handle_tool_call(block.name, block.input, context)

                    if isinstance(result, dict) and result.get("_final"):
                        final_result = result["data"]

                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result),
                        }
                    )

            messages.append({"role": "assistant", "content": assistant_message})

            if final_result is not None:
                return final_result

            if response.stop_reason == "end_turn" and not tool_results:
                text = next(
                    (b["text"] for b in assistant_message if b.get("type") == "text"), ""
                )
                return {"raw_response": text}

            if tool_results:
                messages.append({"role": "user", "content": tool_results})

        return {"error": f"Agent {self.name} exceeded max iterations ({self.MAX_TOOL_ITERATIONS})"}
