from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Awaitable, Callable, Generic, TypeVar

from ..agents import LogisticsAgent, ResourceAgent, VisionAgent
from ..agents.base import ProgressCallback
from ..config import LLMConfig
from ..models.disaster import DisasterEvent
from ..models.hospital import Hospital, ResourceReport
from ..models.route import LogisticsReport
from ..models.victim import VisionReport

T = TypeVar("T")

AgentStartCallback = Callable[[str, int], Awaitable[None]] | None
AgentCompleteCallback = Callable[[str, object, float], Awaitable[None]] | None
AgentErrorCallback = Callable[[str, str], Awaitable[None]] | None


@dataclass
class AgentResult(Generic[T]):
    agent_name: str
    result: T | None
    error: str | None
    elapsed_seconds: float


@dataclass
class SwarmResponse:
    event: DisasterEvent
    vision: AgentResult[VisionReport]
    logistics: AgentResult[LogisticsReport]
    resources: AgentResult[ResourceReport]
    total_elapsed_seconds: float
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def success(self) -> bool:
        return all(r.error is None for r in [self.vision, self.logistics, self.resources])

    @property
    def victims_found(self) -> int:
        return self.vision.result.total_victims_detected if self.vision.result else 0

    @property
    def routes_planned(self) -> int:
        return len(self.logistics.result.routes) if self.logistics.result else 0

    @property
    def assignments_made(self) -> int:
        return len(self.resources.result.assignments) if self.resources.result else 0


class CrisisOrchestrator:
    def __init__(
        self,
        llm_config: LLMConfig | None = None,
        on_progress: ProgressCallback = None,
        on_agent_start: AgentStartCallback = None,
        on_agent_complete: AgentCompleteCallback = None,
        on_agent_error: AgentErrorCallback = None,
    ) -> None:
        self.llm_config = llm_config or LLMConfig.from_env()
        self.on_progress = on_progress
        self.on_agent_start = on_agent_start
        self.on_agent_complete = on_agent_complete
        self.on_agent_error = on_agent_error

    def _progress_for(self, agent_name: str) -> ProgressCallback:
        if not self.on_progress:
            return None
        outer = self.on_progress

        async def cb(name: str, msg: str, detail: str) -> None:
            await outer(agent_name, msg, detail)

        return cb

    def _make_agent(self, cls, agent_name: str):
        return cls(
            model=self.llm_config.litellm_model,
            on_progress=self._progress_for(agent_name),
            extra_kwargs=self.llm_config.extra_kwargs(),
        )

    async def respond_to_disaster(
        self, event: DisasterEvent, hospitals: list[Hospital]
    ) -> SwarmResponse:
        swarm_start = time.monotonic()

        vision_agent = self._make_agent(VisionAgent, "VisionAgent")
        logistics_agent = self._make_agent(LogisticsAgent, "LogisticsAgent")

        # Phase 1: Vision + Logistics concurrently
        if self.on_agent_start:
            await asyncio.gather(
                self.on_agent_start("VisionAgent", 1),
                self.on_agent_start("LogisticsAgent", 1),
            )

        vision_result, logistics_result = await asyncio.gather(
            self._run_vision(vision_agent, event),
            self._run_logistics(logistics_agent, event),
        )

        if self.on_agent_complete:
            coros = [
                self.on_agent_complete("VisionAgent", vision_result.result, vision_result.elapsed_seconds),
                self.on_agent_complete("LogisticsAgent", logistics_result.result, logistics_result.elapsed_seconds),
            ]
            if vision_result.error and self.on_agent_error:
                coros.append(self.on_agent_error("VisionAgent", vision_result.error))
            if logistics_result.error and self.on_agent_error:
                coros.append(self.on_agent_error("LogisticsAgent", logistics_result.error))
            await asyncio.gather(*coros)

        # Phase 2: Resources (uses vision output)
        resource_agent = self._make_agent(ResourceAgent, "ResourceAgent")

        if self.on_agent_start:
            await self.on_agent_start("ResourceAgent", 2)

        if vision_result.result:
            resources_result = await self._run_resources(resource_agent, vision_result.result, hospitals)
        else:
            resources_result = AgentResult(
                agent_name="ResourceAgent",
                result=None,
                error="Skipped: VisionAgent failed",
                elapsed_seconds=0.0,
            )

        if self.on_agent_complete:
            await self.on_agent_complete(
                "ResourceAgent", resources_result.result, resources_result.elapsed_seconds
            )
            if resources_result.error and self.on_agent_error:
                await self.on_agent_error("ResourceAgent", resources_result.error)

        return SwarmResponse(
            event=event,
            vision=vision_result,
            logistics=logistics_result,
            resources=resources_result,
            total_elapsed_seconds=time.monotonic() - swarm_start,
        )

    async def _run_vision(self, agent: VisionAgent, event: DisasterEvent) -> AgentResult[VisionReport]:
        start = time.monotonic()
        try:
            result = await agent.analyze(event)
            return AgentResult("VisionAgent", result, None, time.monotonic() - start)
        except Exception as exc:
            return AgentResult("VisionAgent", None, str(exc), time.monotonic() - start)

    async def _run_logistics(self, agent: LogisticsAgent, event: DisasterEvent) -> AgentResult[LogisticsReport]:
        start = time.monotonic()
        try:
            result = await agent.plan_routes(event)
            return AgentResult("LogisticsAgent", result, None, time.monotonic() - start)
        except Exception as exc:
            return AgentResult("LogisticsAgent", None, str(exc), time.monotonic() - start)

    async def _run_resources(
        self, agent: ResourceAgent, vision: VisionReport, hospitals: list[Hospital]
    ) -> AgentResult[ResourceReport]:
        start = time.monotonic()
        try:
            result = await agent.allocate(vision, hospitals)
            return AgentResult("ResourceAgent", result, None, time.monotonic() - start)
        except Exception as exc:
            return AgentResult("ResourceAgent", None, str(exc), time.monotonic() - start)
