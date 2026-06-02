from __future__ import annotations

import json
import os
import re
from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable

import litellm

litellm.suppress_debug_info = True

ProgressCallback = Callable[[str, str, str], Awaitable[None]] | None


def _try_extract_json(text: str) -> dict | None:
    """Try to extract a JSON object from a text response."""
    text = text.strip()

    # Direct parse
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # JSON inside markdown code block
    for pattern in [r"```json\s*(.*?)\s*```", r"```\s*(.*?)\s*```"]:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group(1))
                if isinstance(result, dict):
                    return result
            except (json.JSONDecodeError, ValueError):
                pass

    # Outermost JSON object (greedy, handles nested braces)
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    result = json.loads(text[start : i + 1])
                    if isinstance(result, dict):
                        return result
                except (json.JSONDecodeError, ValueError):
                    pass
                start = None

    return None


def _is_schema_object(d: dict) -> bool:
    """Return True if the dict looks like a JSON Schema definition, not real data."""
    if d.get("type") in ("object", "array", "string", "number", "integer", "boolean"):
        return bool({"properties", "items", "enum", "description"} & d.keys())
    return False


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

    @property
    def report_tool_name(self) -> str:
        """Name of the tool that submits the final structured report."""
        return ""

    @abstractmethod
    def _handle_tool_call(self, tool_name: str, tool_input: dict[str, Any], context: dict) -> Any: ...

    async def _emit(self, message: str, detail: str = "") -> None:
        if self.on_progress:
            await self.on_progress(self.name, message, detail)

    # ── Tool-call fallback for models that return JSON as text ───────────────

    def _find_text_tool_call(self, text: str) -> tuple[str, dict] | None:
        """
        Some models output tool calls as text instead of structured tool_calls.
        Detect formats like:
          {"name": "scan_zone", "arguments": {...}}
          {"tool": "scan_zone", "parameters": {...}}
        """
        parsed = _try_extract_json(text)
        if not parsed:
            return None

        tool_names = {t["function"]["name"] for t in self.tools}

        # OpenAI-like: {"name": "...", "arguments": {...}}
        name = parsed.get("name") or parsed.get("tool") or parsed.get("function")
        args = parsed.get("arguments") or parsed.get("parameters") or parsed.get("input") or {}
        if isinstance(name, str) and name in tool_names and isinstance(args, dict):
            return name, args

        # Anthropic-like nested: {"type": "tool_use", "name": "...", "input": {...}}
        if parsed.get("type") == "tool_use":
            name = parsed.get("name", "")
            args = parsed.get("input", {})
            if name in tool_names:
                return name, args

        return None

    # ── Main agentic loop ────────────────────────────────────────────────────

    async def run(self, user_message: str, context: dict | None = None) -> dict[str, Any]:
        context = context or {}
        self._iteration_count = 0
        _nudged = False  # whether we already sent the explicit tool-call nudge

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

            # Build assistant turn
            assistant_turn: dict[str, Any] = {"role": "assistant", "content": msg.content}
            if msg.tool_calls:
                assistant_turn["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_turn)

            # ── No tool_calls returned ────────────────────────────────────
            if not msg.tool_calls:
                content = msg.content or ""

                # Fallback 1: model returned a tool call as JSON text
                text_call = self._find_text_tool_call(content)
                if text_call:
                    tool_name, tool_input = text_call
                    await self._emit(f"→ {tool_name} (texto→tool)", "")
                    result = self._handle_tool_call(tool_name, tool_input, context)
                    if isinstance(result, dict) and result.get("_final"):
                        await self._emit("Informe enviado ✓")
                        return result["data"]
                    messages.append({
                        "role": "tool",
                        "tool_call_id": f"text-{self._iteration_count}",
                        "content": json.dumps(result, ensure_ascii=False),
                    })
                    continue

                # Fallback 2: model returned the final report as JSON text
                extracted = _try_extract_json(content)
                if extracted and not _is_schema_object(extracted):
                    await self._emit("Resultado extraído del texto ✓")
                    return extracted

                # Fallback 3: nudge the model once to call the report tool
                if not _nudged and self.report_tool_name:
                    _nudged = True
                    nudge = (
                        f"You must now call the `{self.report_tool_name}` tool "
                        "to submit your complete findings. Do not output text — "
                        "call the tool directly."
                    )
                    await self._emit(f"Reintentando con {self.report_tool_name}…")
                    messages.append({"role": "user", "content": nudge})
                    continue

                return {"raw_response": content}

            # ── Execute tool calls ────────────────────────────────────────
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
