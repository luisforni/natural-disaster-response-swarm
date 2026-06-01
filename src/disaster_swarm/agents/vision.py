from __future__ import annotations

import random
from typing import Any

from ..models.disaster import DisasterEvent
from ..models.victim import VisionReport
from .base import BaseAgent


class VisionAgent(BaseAgent):
    name = "VisionAgent"

    system_prompt = """You are the Vision Analysis Agent of an autonomous disaster response system.

Your mission is to process satellite and drone sensor feeds to produce a precise operational picture:
- Map structural collapse zones with severity ratings
- Detect and locate trapped victims using thermal/optical imagery
- Identify active hazards (fires, floods, gas leaks, unstable structures)
- Assign triage priority (P1–P4) based on visible conditions and estimated survival windows

P1 (Immediate): life-threatening injuries, treatable, survival window < 2 hours
P2 (Delayed): serious injuries, stable for 4–6 hours
P3 (Minor): walking wounded, no immediate threat
P4 (Expectant): unsurvivable injuries or inaccessible

Use the scan_zone tool for each affected zone with different scan types to gather data.
Once you have scanned all zones, call report_findings to submit your final assessment.

Be systematic, prioritize critical zones, and provide actionable intelligence."""

    @property
    def tools(self) -> list[dict]:
        return [
            {
                "name": "scan_zone",
                "description": "Scan an affected zone using satellite/drone imagery. Returns structural damage and victim detection data for the specified scan type.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "zone_id": {"type": "string", "description": "Zone ID to scan"},
                        "scan_type": {
                            "type": "string",
                            "enum": ["thermal", "optical", "structural"],
                            "description": "thermal=body heat detection, optical=visual overview, structural=building integrity",
                        },
                    },
                    "required": ["zone_id", "scan_type"],
                },
            },
            {
                "name": "report_findings",
                "description": "Submit the final vision analysis report with all detected victims and hazards.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "total_victims_detected": {"type": "integer"},
                        "critical_zones": {"type": "array", "items": {"type": "string"}},
                        "victims": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "zone_id": {"type": "string"},
                                    "coordinates": {
                                        "type": "object",
                                        "properties": {
                                            "lat": {"type": "number"},
                                            "lon": {"type": "number"},
                                        },
                                        "required": ["lat", "lon"],
                                    },
                                    "triage_priority": {
                                        "type": "string",
                                        "enum": ["P1", "P2", "P3", "P4"],
                                    },
                                    "estimated_injuries": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                    },
                                    "extraction_difficulty": {
                                        "type": "string",
                                        "enum": ["low", "medium", "high", "extreme"],
                                    },
                                    "requires_specialty": {
                                        "type": "string",
                                        "description": "Required medical specialty if any",
                                    },
                                },
                                "required": [
                                    "id",
                                    "zone_id",
                                    "coordinates",
                                    "triage_priority",
                                    "estimated_injuries",
                                    "extraction_difficulty",
                                ],
                            },
                        },
                        "hazards": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "type": {"type": "string"},
                                    "zone_id": {"type": "string"},
                                    "severity": {"type": "string"},
                                    "description": {"type": "string"},
                                },
                                "required": ["type", "zone_id", "severity"],
                            },
                        },
                    },
                    "required": ["total_victims_detected", "critical_zones", "victims", "hazards"],
                },
            },
        ]

    def _handle_tool_call(
        self, tool_name: str, tool_input: dict[str, Any], context: dict
    ) -> Any:
        if tool_name == "scan_zone":
            return self._simulate_zone_scan(tool_input, context)
        if tool_name == "report_findings":
            return {"_final": True, "data": tool_input}
        return {"error": f"Unknown tool: {tool_name}"}

    def _simulate_zone_scan(self, tool_input: dict, context: dict) -> dict:
        zone_id = tool_input["zone_id"]
        scan_type = tool_input["scan_type"]
        zones_data = context.get("zones_data", {})
        zone = zones_data.get(zone_id, {})

        severity = zone.get("severity", "medium")
        estimated_trapped = zone.get("estimated_trapped", 5)
        collapse_pct = zone.get("structure_collapse_pct", 40)
        center = zone.get("center", {"lat": 4.7110, "lon": -74.0721})

        rng = random.Random(hash(zone_id + scan_type))

        if scan_type == "thermal":
            heat_signatures = rng.randint(
                max(1, estimated_trapped - 3), estimated_trapped + 5
            )
            return {
                "zone_id": zone_id,
                "scan_type": "thermal",
                "heat_signatures_detected": heat_signatures,
                "signatures": [
                    {
                        "id": f"{zone_id}-T{i:02d}",
                        "lat": center["lat"] + rng.uniform(-0.002, 0.002),
                        "lon": center["lon"] + rng.uniform(-0.002, 0.002),
                        "temperature_c": rng.uniform(34.5, 37.2),
                        "signal_strength": rng.choice(["strong", "moderate", "weak"]),
                        "buried_depth_est_m": rng.uniform(0.3, 3.5) if severity == "critical" else rng.uniform(0.1, 1.5),
                    }
                    for i in range(heat_signatures)
                ],
                "noise_interference": "low" if severity != "critical" else "moderate",
            }

        elif scan_type == "optical":
            debris_fields = rng.randint(2, 6) if severity == "critical" else rng.randint(1, 3)
            return {
                "zone_id": zone_id,
                "scan_type": "optical",
                "visible_debris_fields": debris_fields,
                "estimated_collapse_area_m2": collapse_pct * rng.uniform(800, 1200),
                "visible_victims": rng.randint(0, max(1, estimated_trapped // 3)),
                "active_fires": rng.randint(0, 2) if severity in ["critical", "high"] else 0,
                "flooding_present": "flood" in zone.get("hazards", []),
                "access_points_identified": [
                    f"Access-{zone_id}-{chr(65 + i)}"
                    for i in range(rng.randint(1, 3))
                ],
            }

        elif scan_type == "structural":
            compromised = int(collapse_pct)
            return {
                "zone_id": zone_id,
                "scan_type": "structural",
                "buildings_assessed": rng.randint(8, 25),
                "completely_collapsed": max(1, compromised // 25),
                "partially_collapsed": max(2, compromised // 12),
                "structurally_unsafe": max(3, compromised // 8),
                "void_spaces_detected": rng.randint(2, 8),
                "gas_leak_indicators": rng.random() > 0.6 if severity == "critical" else rng.random() > 0.85,
                "secondary_collapse_risk": "high" if collapse_pct > 70 else "medium" if collapse_pct > 40 else "low",
            }

        return {"error": f"Unknown scan type: {scan_type}"}

    async def analyze(self, event: DisasterEvent) -> VisionReport:
        zones_data = {
            zone.id: {
                "severity": zone.severity.value,
                "estimated_trapped": zone.estimated_trapped,
                "structure_collapse_pct": zone.structure_collapse_pct,
                "center": {"lat": zone.center.lat, "lon": zone.center.lon},
                "hazards": zone.hazards,
                "accessible_by_road": zone.accessible_by_road,
            }
            for zone in event.affected_zones
        }

        zone_summary = "\n".join(
            f"  - Zone {z.id} ({z.name}): severity={z.severity.value}, "
            f"est_trapped={z.estimated_trapped}, collapse={z.structure_collapse_pct:.0f}%, "
            f"hazards={z.hazards}"
            for z in event.affected_zones
        )

        user_message = f"""DISASTER EVENT RECEIVED
Type: {event.disaster_type.value.upper()} | Magnitude: {event.magnitude}
Time: {event.timestamp.isoformat()}
Epicenter: {event.epicenter}
Total estimated trapped: {event.total_estimated_trapped}

Affected zones ({len(event.affected_zones)} total):
{zone_summary}

MISSION: Scan all zones systematically. Use thermal scans to locate trapped victims,
optical to assess visible damage, and structural to evaluate collapse risk.
Generate a complete victim manifest and hazard map. Report all findings."""

        result = await self.run(user_message, context={"zones_data": zones_data})
        return VisionReport(**result)
