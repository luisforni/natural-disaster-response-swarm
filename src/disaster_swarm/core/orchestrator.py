from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Generic, TypeVar

from ..agents import LogisticsAgent, ResourceAgent, VisionAgent
from ..models.disaster import DisasterEvent
from ..models.hospital import Hospital, ResourceReport
from ..models.route import LogisticsReport
from ..models.victim import VisionReport

T = TypeVar("T")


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
        return all(
            r.error is None for r in [self.vision, self.logistics, self.resources]
        )

    @property
    def victims_found(self) -> int:
        if self.vision.result:
            return self.vision.result.total_victims_detected
        return 0

    @property
    def routes_planned(self) -> int:
        if self.logistics.result:
            return len(self.logistics.result.routes)
        return 0

    @property
    def assignments_made(self) -> int:
        if self.resources.result:
            return len(self.resources.result.assignments)
        return 0


class CrisisOrchestrator:
    def __init__(self) -> None:
        self.vision_agent = VisionAgent()
        self.logistics_agent = LogisticsAgent()
        self.resource_agent = ResourceAgent()

    async def respond_to_disaster(
        self, event: DisasterEvent, hospitals: list[Hospital]
    ) -> SwarmResponse:
        swarm_start = time.monotonic()

        # Phase 1: Vision + Logistics run concurrently (both need only the event)
        vision_task = asyncio.create_task(self._run_vision(event))
        logistics_task = asyncio.create_task(self._run_logistics(event))

        vision_result, logistics_result = await asyncio.gather(
            vision_task, logistics_task
        )

        # Phase 2: Resource allocation uses vision output (victim data)
        if vision_result.result:
            resources_result = await self._run_resources(vision_result.result, hospitals)
        else:
            resources_result = AgentResult(
                agent_name="ResourceAgent",
                result=None,
                error="Skipped: VisionAgent failed to produce victim data",
                elapsed_seconds=0.0,
            )

        total_elapsed = time.monotonic() - swarm_start

        return SwarmResponse(
            event=event,
            vision=vision_result,
            logistics=logistics_result,
            resources=resources_result,
            total_elapsed_seconds=total_elapsed,
        )

    async def _run_vision(self, event: DisasterEvent) -> AgentResult[VisionReport]:
        start = time.monotonic()
        try:
            result = await self.vision_agent.analyze(event)
            return AgentResult(
                agent_name="VisionAgent",
                result=result,
                error=None,
                elapsed_seconds=time.monotonic() - start,
            )
        except Exception as exc:
            return AgentResult(
                agent_name="VisionAgent",
                result=None,
                error=str(exc),
                elapsed_seconds=time.monotonic() - start,
            )

    async def _run_logistics(self, event: DisasterEvent) -> AgentResult[LogisticsReport]:
        start = time.monotonic()
        try:
            result = await self.logistics_agent.plan_routes(event)
            return AgentResult(
                agent_name="LogisticsAgent",
                result=result,
                error=None,
                elapsed_seconds=time.monotonic() - start,
            )
        except Exception as exc:
            return AgentResult(
                agent_name="LogisticsAgent",
                result=None,
                error=str(exc),
                elapsed_seconds=time.monotonic() - start,
            )

    async def _run_resources(
        self, vision_report: VisionReport, hospitals: list[Hospital]
    ) -> AgentResult[ResourceReport]:
        start = time.monotonic()
        try:
            result = await self.resource_agent.allocate(vision_report, hospitals)
            return AgentResult(
                agent_name="ResourceAgent",
                result=result,
                error=None,
                elapsed_seconds=time.monotonic() - start,
            )
        except Exception as exc:
            return AgentResult(
                agent_name="ResourceAgent",
                result=None,
                error=str(exc),
                elapsed_seconds=time.monotonic() - start,
            )
