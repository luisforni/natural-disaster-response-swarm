from __future__ import annotations

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()

from .core import CrisisOrchestrator  # noqa: E402
from .simulation import ScenarioGenerator  # noqa: E402
from .ui import SwarmDashboard  # noqa: E402


async def run(scenario: str = "bogota") -> None:
    dashboard = SwarmDashboard()
    dashboard.print_banner()

    generator = ScenarioGenerator(seed=42)

    if scenario == "medellin":
        event, hospitals = generator.earthquake_medellin()
    else:
        event, hospitals = generator.earthquake_bogota()

    dashboard.print_event(event)

    dashboard.console.print()
    dashboard.console.print("[bold yellow]Deploying swarm agents...[/bold yellow]")
    dashboard.console.print(
        "[dim]  Phase 1: VisionAgent + LogisticsAgent (concurrent)[/dim]"
    )
    dashboard.console.print(
        "[dim]  Phase 2: ResourceAgent (uses vision output)[/dim]\n"
    )

    orchestrator = CrisisOrchestrator()
    response = await orchestrator.respond_to_disaster(event, hospitals)

    dashboard.print_swarm_result(response)

    dashboard.console.print()
    dashboard.console.print(
        f"[dim]Total swarm response time: {response.total_elapsed_seconds:.2f}s[/dim]"
    )


def main() -> None:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "bogota"
    asyncio.run(run(scenario))


if __name__ == "__main__":
    main()
