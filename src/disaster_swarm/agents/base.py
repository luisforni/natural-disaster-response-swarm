from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable

import litellm

litellm.suppress_debug_info = True

ProgressCallback = Callable[[str, str, str], Awaitable[None]] | None


class BaseAgent(ABC):
    MAX_TOKENS = 8192
    MAX_TOOL_ITERATIONS = 12

    def __init__(
        self,
        model: str | None = None,
        on_progress: ProgressCallback = None,
        extra_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.model = model or os.getenv("LLM_MODEL", "ollama/llama3.1")
        self.on_progress = on_progress
        self._extra_kwargs = extra_kwargs or {}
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

    async def _emit(self, message: str, detail: str = "") -> None:
        if self.on_progress:
            await self.on_progress(self.name, message, detail)

    async def run(self, user_message: str, context: dict | None = None) -> dict[str, Any]:
        context = context or {}
        self._iteration_count = 0

        messages: list[dict] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message},
        ]

        while self._iteration_count < self.MAX_TOOL_ITERATIONS:
            self._iteration_count += 1
            await self._emit(f"Procesando (iteración {self._iteration_count})")

            kwargs: dict[str, Any] = {
                "model": self.model,
                "max_tokens": self.MAX_TOKENS,
                "messages": messages,
                "tools": self.tools,
                "tool_choice": "auto",
                **self._extra_kwargs,
            }

            response = await litellm.acompletion(**kwargs)
            choice = response.choices[0]
            msg = choice.message

            # Build assistant turn for the conversation history
            assistant_turn: dict[str, Any] = {"role": "assistant", "content": msg.content}
            if msg.tool_calls:
                assistant_turn["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_turn)

            if not msg.tool_calls:
                return {"raw_response": msg.content or ""}

            # Execute each tool call
            final_result: dict | None = None
            for tc in msg.tool_calls:
                tool_name = tc.function.name
                tool_input = json.loads(tc.function.arguments)

                await self._emit(
                    f"→ {tool_name}",
                    json.dumps(tool_input, ensure_ascii=False)[:300],
                )

                result = self._handle_tool_call(tool_name, tool_input, context)

                if isinstance(result, dict) and result.get("_final"):
                    final_result = result["data"]

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False),
                })

            if final_result is not None:
                await self._emit("Informe enviado ✓")
                return final_result

        return {"error": f"Agent {self.name} superó el límite de iteraciones ({self.MAX_TOOL_ITERATIONS})"}
