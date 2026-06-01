from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from ..core.orchestrator import SwarmResponse
from ..models.disaster import DisasterEvent, SeverityLevel
from ..models.victim import TriagePriority

console = Console()

SEVERITY_COLORS = {
    SeverityLevel.CRITICAL: "bold red",
    SeverityLevel.HIGH: "bold yellow",
    SeverityLevel.MEDIUM: "yellow",
    SeverityLevel.LOW: "green",
}

TRIAGE_COLORS = {
    TriagePriority.P1: "bold red",
    TriagePriority.P2: "bold yellow",
    TriagePriority.P3: "green",
    TriagePriority.P4: "dim",
}


class SwarmDashboard:
    def __init__(self) -> None:
        self.console = console

    def print_banner(self) -> None:
        banner = """
[bold red]  ██████╗ ██╗███████╗ █████╗ ███████╗████████╗███████╗██████╗
  ██╔══██╗██║██╔════╝██╔══██╗██╔════╝╚══██╔══╝██╔════╝██╔══██╗
  ██║  ██║██║███████╗███████║███████╗   ██║   █████╗  ██████╔╝
  ██║  ██║██║╚════██║██╔══██║╚════██║   ██║   ██╔══╝  ██╔══██╗
  ██████╔╝██║███████║██║  ██║███████║   ██║   ███████╗██║  ██║
  ╚═════╝ ╚═╝╚══════╝╚═╝  ╚═╝╚══════╝   ╚═╝   ╚══════╝╚═╝  ╚═╝[/bold red]

[bold white]  SWARM  ·  Natural Disaster Response System[/bold white]
[dim]  Multi-agent autonomous crisis coordination · Powered by Claude[/dim]"""
        self.console.print(banner)
        self.console.print()

    def print_event(self, event: DisasterEvent) -> None:
        self.console.print(
            Rule(f"[bold red]DISASTER EVENT — {event.disaster_type.value.upper()}[/bold red]")
        )

        info = Table.grid(padding=(0, 2))
        info.add_column(style="dim")
        info.add_column(style="bold white")
        info.add_row("Event ID", event.id)
        info.add_row("Type", f"[bold red]{event.disaster_type.value.upper()}[/bold red]")
        info.add_row("Magnitude", f"[bold red]{event.magnitude}[/bold red]")
        info.add_row("Epicenter", str(event.epicenter))
        info.add_row("Timestamp", event.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"))
        info.add_row("Est. trapped", f"[bold red]{event.total_estimated_trapped}[/bold red]")
        info.add_row("Description", event.description)

        self.console.print(Panel(info, title="[bold]Event Details[/bold]", border_style="red"))

        zone_table = Table(
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold cyan",
        )
        zone_table.add_column("Zone ID", style="cyan")
        zone_table.add_column("Name")
        zone_table.add_column("Severity")
        zone_table.add_column("Collapse", justify="right")
        zone_table.add_column("Trapped", justify="right")
        zone_table.add_column("Road Access")
        zone_table.add_column("Hazards")

        for zone in sorted(event.affected_zones, key=lambda z: z.estimated_trapped, reverse=True):
            severity_text = Text(zone.severity.value.upper(), style=SEVERITY_COLORS[zone.severity])
            road = "[green]YES[/green]" if zone.accessible_by_road else "[red]NO[/red]"
            zone_table.add_row(
                zone.id,
                zone.name,
                severity_text,
                f"{zone.structure_collapse_pct:.0f}%",
                str(zone.estimated_trapped),
                road,
                ", ".join(zone.hazards[:2]) or "—",
            )

        self.console.print(Panel(zone_table, title="[bold]Affected Zones[/bold]", border_style="red"))

    def make_progress() -> Progress:
        return Progress(
            SpinnerColumn(),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            TimeElapsedColumn(),
        )

    def print_swarm_result(self, response: SwarmResponse) -> None:
        self.console.print()
        self.console.print(
            Rule(f"[bold green]SWARM RESPONSE COMPLETE — {response.total_elapsed_seconds:.1f}s[/bold green]")
        )

        # Summary panel
        summary = Table.grid(padding=(0, 3))
        summary.add_column(style="dim")
        summary.add_column(style="bold white")
        summary.add_row("Victims located", f"[bold red]{response.victims_found}[/bold red]")
        summary.add_row("Routes planned", f"[bold cyan]{response.routes_planned}[/bold cyan]")
        summary.add_row("Hospital assignments", f"[bold green]{response.assignments_made}[/bold green]")
        summary.add_row(
            "Vision Agent",
            f"[green]OK ({response.vision.elapsed_seconds:.1f}s)[/green]"
            if not response.vision.error
            else f"[red]FAILED: {response.vision.error}[/red]",
        )
        summary.add_row(
            "Logistics Agent",
            f"[green]OK ({response.logistics.elapsed_seconds:.1f}s)[/green]"
            if not response.logistics.error
            else f"[red]FAILED: {response.logistics.error}[/red]",
        )
        summary.add_row(
            "Resource Agent",
            f"[green]OK ({response.resources.elapsed_seconds:.1f}s)[/green]"
            if not response.resources.error
            else f"[red]FAILED: {response.resources.error}[/red]",
        )
        self.console.print(
            Panel(summary, title="[bold]Swarm Summary[/bold]", border_style="green")
        )

        if response.vision.result:
            self._print_vision_report(response)
        if response.logistics.result:
            self._print_logistics_report(response)
        if response.resources.result:
            self._print_resources_report(response)

    def _print_vision_report(self, response: SwarmResponse) -> None:
        report = response.vision.result
        self.console.print()
        self.console.print(Rule("[bold cyan]VISION AGENT — Victim Manifest[/bold cyan]"))

        if not report.victims:
            self.console.print("[yellow]No victims detected[/yellow]")
            return

        t = Table(box=box.SIMPLE_HEAVY, header_style="bold cyan", show_header=True)
        t.add_column("Victim ID", style="cyan")
        t.add_column("Zone")
        t.add_column("Priority")
        t.add_column("Injuries")
        t.add_column("Extraction")
        t.add_column("Specialty")

        for v in sorted(report.victims, key=lambda x: x.triage_priority.value):
            prio = Text(v.triage_priority.value, style=TRIAGE_COLORS[v.triage_priority])
            t.add_row(
                v.id,
                v.zone_id,
                prio,
                ", ".join(v.estimated_injuries[:2]),
                v.extraction_difficulty.value,
                v.requires_specialty or "—",
            )
        self.console.print(t)

        if report.hazards:
            self.console.print(
                f"[dim]Active hazards: {', '.join(h.type for h in report.hazards[:5])}[/dim]"
            )

    def _print_logistics_report(self, response: SwarmResponse) -> None:
        report = response.logistics.result
        self.console.print()
        self.console.print(Rule("[bold cyan]LOGISTICS AGENT — Route Plan[/bold cyan]"))

        t = Table(box=box.SIMPLE_HEAVY, header_style="bold cyan")
        t.add_column("Route ID", style="cyan")
        t.add_column("Destination Zone")
        t.add_column("Vehicle")
        t.add_column("ETA (min)", justify="right")
        t.add_column("Distance", justify="right")
        t.add_column("Status")

        status_styles = {"clear": "green", "caution": "yellow", "restricted": "red"}

        for route in response.logistics.result.routes:
            status_style = status_styles.get(route.status.value, "white")
            t.add_row(
                route.id,
                route.destination_zone,
                route.vehicle_type.value,
                str(route.estimated_time_min),
                f"{route.distance_km:.1f} km",
                Text(route.status.value.upper(), style=status_style),
            )
        self.console.print(t)

        if report.recommended_staging_areas:
            self.console.print(
                f"[dim]Staging areas: {', '.join(report.recommended_staging_areas[:3])}[/dim]"
            )

        if report.blocked_roads:
            self.console.print(
                f"[red dim]Blocked: {', '.join(report.blocked_roads[:4])}[/red dim]"
            )

    def _print_resources_report(self, response: SwarmResponse) -> None:
        report = response.resources.result
        self.console.print()
        self.console.print(Rule("[bold cyan]RESOURCE AGENT — Hospital Assignments[/bold cyan]"))

        t = Table(box=box.SIMPLE_HEAVY, header_style="bold cyan")
        t.add_column("Victim ID", style="cyan")
        t.add_column("Hospital")
        t.add_column("Transport")
        t.add_column("Dispatch Priority", justify="right")
        t.add_column("Justification")

        transport_styles = {"ambulance": "white", "helicopter": "bold yellow", "rescue_vehicle": "dim"}

        for a in sorted(report.assignments, key=lambda x: x.priority):
            t.add_row(
                a.victim_id,
                a.hospital_name,
                Text(a.transport_type, style=transport_styles.get(a.transport_type, "white")),
                f"#{a.priority}",
                a.justification[:60] + ("…" if len(a.justification) > 60 else ""),
            )
        self.console.print(t)

        if report.overloaded_hospitals:
            self.console.print(
                f"[red]WARNING — Overloaded: {', '.join(report.overloaded_hospitals)}[/red]"
            )

        if report.additional_resources_needed:
            for resource in report.additional_resources_needed:
                self.console.print(f"[yellow]⚠ Additional resource needed: {resource}[/yellow]")
