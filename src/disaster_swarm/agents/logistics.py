from __future__ import annotations

import random
from typing import Any

from ..models.disaster import DisasterEvent
from ..models.route import LogisticsReport
from .base import BaseAgent


class LogisticsAgent(BaseAgent):
    name = "LogisticsAgent"

    system_prompt = """You are the Logistics and Route Planning Agent of an autonomous disaster response system.

Your mission is to calculate the safest and most efficient access routes for rescue operations:
- Assess current road conditions accounting for earthquake/flood damage
- Identify blocked, compromised, or completely impassable road segments
- Calculate optimal routes for each vehicle type (ambulance, fire truck, helicopter, rescue team)
- Identify strategic staging areas for rescue teams near affected zones
- Prioritize routes to critical zones first

Vehicle constraints:
- Ambulance: needs roads ≥ 3.5m wide, cannot handle >15% gradient or debris
- Fire truck: needs roads ≥ 4m wide, specialized for fire hazard zones
- Helicopter: ignores road conditions, prioritize for inaccessible zones
- Rescue team: can use any passable path including rubble traversal

Use check_road_segment to evaluate specific routes, calculate_route for full path planning,
and report_routes when you have the complete operational logistics plan."""

    @property
    def tools(self) -> list[dict]:
        return [
            {
                "name": "check_road_segment",
                "description": "Check the status of a road segment between two locations.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "segment_id": {"type": "string"},
                        "from_location": {"type": "string"},
                        "to_location": {"type": "string"},
                    },
                    "required": ["segment_id", "from_location", "to_location"],
                },
            },
            {
                "name": "calculate_route",
                "description": "Calculate the optimal route to a zone for a specific vehicle type.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "origin": {"type": "string", "description": "Origin location or base"},
                        "destination_zone": {"type": "string", "description": "Target zone ID"},
                        "vehicle_type": {
                            "type": "string",
                            "enum": ["ambulance", "fire_truck", "helicopter", "rescue_team"],
                        },
                    },
                    "required": ["origin", "destination_zone", "vehicle_type"],
                },
            },
            {
                "name": "report_routes",
                "description": "Submit the complete logistics and route planning report.",
                "input_schema": {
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
                                    "waypoints": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                    },
                                    "status": {
                                        "type": "string",
                                        "enum": ["clear", "caution", "restricted"],
                                    },
                                    "alternative_available": {"type": "boolean"},
                                },
                                "required": [
                                    "id",
                                    "origin",
                                    "destination_zone",
                                    "vehicle_type",
                                    "estimated_time_min",
                                    "distance_km",
                                    "waypoints",
                                    "status",
                                ],
                            },
                        },
                        "blocked_roads": {"type": "array", "items": {"type": "string"}},
                        "recommended_staging_areas": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "required": ["routes", "blocked_roads", "recommended_staging_areas"],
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
        blocked_segments = context.get("blocked_segments", set())
        caution_segments = context.get("caution_segments", set())

        rng = random.Random(hash(segment_id))

        if segment_id in blocked_segments or rng.random() < 0.25:
            return {
                "segment_id": segment_id,
                "status": "blocked",
                "reason": rng.choice([
                    "structural collapse on road",
                    "massive debris field",
                    "bridge structural failure",
                    "landslide covering road",
                ]),
                "passable_by_helicopter": True,
                "estimated_clearance_hours": rng.randint(4, 48),
            }
        elif segment_id in caution_segments or rng.random() < 0.35:
            return {
                "segment_id": segment_id,
                "status": "caution",
                "reason": rng.choice([
                    "partial debris, single lane",
                    "surface cracks, reduced speed required",
                    "minor flooding, passable",
                    "overhead hazard, emergency vehicles only",
                ]),
                "speed_limit_kmh": rng.choice([10, 20, 30]),
                "passable_by": ["ambulance", "rescue_team"],
            }
        else:
            return {
                "segment_id": segment_id,
                "status": "clear",
                "speed_limit_kmh": rng.choice([40, 60, 80]),
                "surface_condition": rng.choice(["good", "minor_damage"]),
                "traffic_level": rng.choice(["none", "low", "moderate"]),
            }

    def _simulate_route_calculation(self, tool_input: dict, context: dict) -> dict:
        origin = tool_input["origin"]
        destination = tool_input["destination_zone"]
        vehicle = tool_input["vehicle_type"]
        zones_data = context.get("zones_data", {})
        zone = zones_data.get(destination, {})

        rng = random.Random(hash(origin + destination + vehicle))

        base_distance = zone.get("distance_from_base_km", rng.uniform(3, 25))
        severity = zone.get("severity", "medium")

        time_multiplier = {
            "critical": 1.8,
            "high": 1.4,
            "medium": 1.1,
            "low": 1.0,
        }.get(severity, 1.0)

        speed_kmh = {
            "ambulance": 45,
            "fire_truck": 35,
            "helicopter": 150,
            "rescue_team": 15,
        }.get(vehicle, 30)

        base_time = int((base_distance / speed_kmh) * 60 * time_multiplier)
        is_clear = rng.random() > 0.4

        waypoints = [
            f"Checkpoint-{destination}-{i+1}"
            for i in range(rng.randint(1, 3))
        ]

        return {
            "origin": origin,
            "destination_zone": destination,
            "vehicle_type": vehicle,
            "distance_km": round(base_distance, 1),
            "estimated_time_min": base_time,
            "status": "clear" if is_clear else "caution",
            "waypoints": waypoints,
            "fuel_required_l": round(base_distance * rng.uniform(0.08, 0.15), 1),
            "alternative_route_exists": rng.random() > 0.5,
            "notes": "Helicopter recommended due to inaccessibility" if not zone.get("accessible_by_road", True) else "",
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
            f"road_access={'YES' if z.accessible_by_road else 'NO (helicopter required)'}, "
            f"hazards={z.hazards}"
            for z in event.affected_zones
        )

        user_message = f"""LOGISTICS MISSION — {event.disaster_type.value.upper()} RESPONSE
Epicenter: {event.epicenter} | Magnitude: {event.magnitude}

Affected zones requiring access ({len(event.affected_zones)} zones):
{zone_summary}

Available assets at base:
- 8x Ambulances (ALS capable)
- 3x Fire & Rescue trucks
- 2x Medical helicopters (HEMS)
- 4x Urban Search & Rescue (USAR) teams

MISSION:
1. Check key road segments for each zone
2. Calculate optimal routes for each zone (prioritize critical zones)
3. Ensure helicopter routes for road-inaccessible zones
4. Identify 2-3 forward staging areas near the epicenter
5. Report complete logistics plan"""

        result = await self.run(user_message, context={"zones_data": zones_data})
        return LogisticsReport(**result)
