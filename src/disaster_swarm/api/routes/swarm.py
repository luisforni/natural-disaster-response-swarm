from __future__ import annotations

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ...config import LLMConfig
from ...core.orchestrator import CrisisOrchestrator
from ...simulation import ScenarioGenerator
from ..schemas import StartSwarmRequest

router = APIRouter(tags=["swarm"])

_generator = ScenarioGenerator(seed=42)


@router.websocket("/ws/swarm")
async def swarm_websocket(websocket: WebSocket) -> None:
    await websocket.accept()

    async def send(msg: dict) -> None:
        await websocket.send_text(json.dumps(msg, default=str))

    try:
        raw = await websocket.receive_text()
        req = StartSwarmRequest(**json.loads(raw))

        await send({"type": "connected", "scenario": req.scenario, "provider": req.provider, "model": req.model})

        if req.scenario == "medellin":
            event, hospitals = _generator.earthquake_medellin()
        else:
            event, hospitals = _generator.earthquake_bogota()

        await send({"type": "event_loaded", "data": event.model_dump(mode="json")})

        # ── Callbacks ────────────────────────────────────────────────────────
        async def on_progress(agent: str, message: str, detail: str) -> None:
            await send({"type": "agent_progress", "agent": agent, "message": message, "detail": detail})

        async def on_agent_start(agent: str, phase: int) -> None:
            await send({"type": "agent_start", "agent": agent, "phase": phase})

        async def on_agent_complete(agent: str, result: object, elapsed: float) -> None:
            payload: dict = {"type": "agent_complete", "agent": agent, "elapsed": round(elapsed, 2)}
            if result is not None:
                payload["result"] = result.model_dump(mode="json")
            await send(payload)

        async def on_agent_error(agent: str, error: str) -> None:
            await send({"type": "agent_error", "agent": agent, "error": error})

        # ── Run swarm ────────────────────────────────────────────────────────
        llm_config = LLMConfig(provider=req.provider, model=req.model)
        orchestrator = CrisisOrchestrator(
            llm_config=llm_config,
            on_progress=on_progress,
            on_agent_start=on_agent_start,
            on_agent_complete=on_agent_complete,
            on_agent_error=on_agent_error,
        )

        response = await orchestrator.respond_to_disaster(event, hospitals)

        await send(
            {
                "type": "swarm_complete",
                "elapsed": round(response.total_elapsed_seconds, 2),
                "summary": {
                    "victims_found": response.victims_found,
                    "routes_planned": response.routes_planned,
                    "assignments_made": response.assignments_made,
                    "success": response.success,
                },
            }
        )

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await send({"type": "error", "message": str(exc)})
        except Exception:
            pass
