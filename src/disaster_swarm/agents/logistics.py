from __future__ import annotations

import random
from typing import Any

from ..models.disaster import DisasterEvent
from ..models.route import LogisticsReport
from .base import BaseAgent, ProgressCallback


class LogisticsAgent(BaseAgent):
    name = "LogisticsAgent"

    system_prompt = """You are the Logistics and Route Planning Agent of an autonomous disaster response system.

Your mission is to calculate the safest and most efficient access routes for rescue operations:
- Assess current road conditions accounting for disaster damage
- Identify blocked, compromised, or impassable road segments
- Calculate optimal routes for each vehicle type
- Identify strategic staging areas near affected zones

Vehicle constraints:
- ambulance: roads ≥3.5m, no debris, gradient <15%
- fire_truck: roads ≥4m, specialized for fire zones
- helicopter: ignores roads, use for inaccessible zones
- rescue_team: any passable path

Use check_road_segment to evaluate routes, calculate_route for path planning,
then report_routes with the complete logistics plan."""

    report_tool_name = "report_routes"

    def __init__(self, model: str | None = None, on_progress: ProgressCallback = None, **kw: Any) -> None:
        super().__init__(model=model, on_progress=on_progress, **kw)

    @property
    def tools(self) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "check_road_segment",
                    "description": "Check the status of a road segment between two locations.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "segment_id": {"type": "string"},
                            "from_location": {"type": "string"},
                            "to_location": {"type": "string"},
                        },
                        "required": ["segment_id", "from_location", "to_location"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate_route",
                    "description": "Calculate optimal route to a zone for a specific vehicle type.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "origin": {"type": "string"},
                            "destination_zone": {"type": "string"},
                            "vehicle_type": {
                                "type": "string",
                                "enum": ["ambulance", "fire_truck", "helicopter", "rescue_team"],
                            },
                        },
                        "required": ["origin", "destination_zone", "vehicle_type"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "report_routes",
                    "description": "Submit the complete logistics and route planning report.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "routes": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string"},
                                        "origin": {"type": "string"},
                                        "destination_zone": {"type": "string"},
                                        "vehicle_type": {"type": "string"},
                                        "estimated_time_min": {"type": "integer"},
                                        "distance_km": {"type": "number"},
                                        "waypoints": {"type": "array", "items": {"type": "string"}},
                                        "status": {"type": "string", "enum": ["clear", "caution", "restricted"]},
                                        "alternative_available": {"type": "boolean"},
                                    },
                                    "required": ["id", "origin", "destination_zone", "vehicle_type",
                                                 "estimated_time_min", "distance_km", "waypoints", "status"],
                                },
                            },
                            "blocked_roads": {"type": "array", "items": {"type": "string"}},
                            "recommended_staging_areas": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["routes", "blocked_roads", "recommended_staging_areas"],
                    },
                },
            },
        ]

    def _handle_tool_call(
        self, tool_name: str, tool_input: dict[str, Any], context: dict
    ) -> Any:
        if tool_name == "check_road_segment":
            return self._simulate_road_check(tool_input, context)
        if tool_name == "calculate_route":
            return self._simulate_route_calculation(tool_input, context)
        if tool_name == "report_routes":
            return {"_final": True, "data": tool_input}
        return {"error": f"Unknown tool: {tool_name}"}

    def _simulate_road_check(self, tool_input: dict, context: dict) -> dict:
        segment_id = tool_input["segment_id"]
        rng = random.Random(hash(segment_id))

        if rng.random() < 0.25:
            return {
                "segment_id": segment_id,
                "status": "blocked",
                "reason": rng.choice(["structural collapse", "debris field", "bridge failure", "landslide"]),
                "passable_by_helicopter": True,
                "estimated_clearance_hours": rng.randint(4, 48),
            }
        if rng.random() < 0.35:
            return {
                "segment_id": segment_id,
                "status": "caution",
                "reason": rng.choice(["partial debris", "surface cracks", "minor flooding", "overhead hazard"]),
                "speed_limit_kmh": rng.choice([10, 20, 30]),
                "passable_by": ["ambulance", "rescue_team"],
            }
        return {
            "segment_id": segment_id,
            "status": "clear",
            "speed_limit_kmh": rng.choice([40, 60, 80]),
            "surface_condition": rng.choice(["good", "minor_damage"]),
        }

    def _simulate_route_calculation(self, tool_input: dict, context: dict) -> dict:
        origin = tool_input["origin"]
        destination = tool_input["destination_zone"]
        vehicle = tool_input["vehicle_type"]
        zone = context.get("zones_data", {}).get(destination, {})

        rng = random.Random(hash(origin + destination + vehicle))
        base_dist = zone.get("distance_from_base_km", rng.uniform(3, 25))
        time_mult = {"critical": 1.8, "high": 1.4, "medium": 1.1, "low": 1.0}.get(zone.get("severity", "medium"), 1.0)
        speed = {"ambulance": 45, "fire_truck": 35, "helicopter": 150, "rescue_team": 15}.get(vehicle, 30)
        eta = int((base_dist / speed) * 60 * time_mult)

        return {
            "origin": origin,
            "destination_zone": destination,
            "vehicle_type": vehicle,
            "distance_km": round(base_dist, 1),
            "estimated_time_min": eta,
            "status": "clear" if rng.random() > 0.4 else "caution",
            "waypoints": [f"Checkpoint-{destination}-{i+1}" for i in range(rng.randint(1, 3))],
            "alternative_route_exists": rng.random() > 0.5,
            "notes": "Helicopter recommended" if not zone.get("accessible_by_road", True) else "",
        }

    async def plan_routes(self, event: DisasterEvent) -> LogisticsReport:
        zones_data = {
            zone.id: {
                "severity": zone.severity.value,
                "name": zone.name,
                "accessible_by_road": zone.accessible_by_road,
                "distance_from_base_km": zone.center.distance_km(event.epicenter) + 2,
                "hazards": zone.hazards,
            }
            for zone in event.affected_zones
        }

        zone_summary = "\n".join(
            f"  - {z.id} ({z.name}): severity={z.severity.value}, "
            f"road={'YES' if z.accessible_by_road else 'NO'}, hazards={z.hazards}"
            for z in event.affected_zones
        )

        user_message = f"""LOGISTICS MISSION — {event.disaster_type.value.upper()} M{event.magnitude}

Affected zones:
{zone_summary}

Assets: 8x Ambulances, 3x Fire trucks, 2x Helicopters, 4x USAR teams

MISSION: Check road segments, calculate routes per zone and vehicle type,
identify 2–3 staging areas. Prioritize critical zones. Report complete plan."""

        result = await self.run(user_message, context={"zones_data": zones_data})
        return LogisticsReport(**result)
