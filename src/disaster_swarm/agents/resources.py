from __future__ import annotations

from typing import Any

from ..models.hospital import Hospital, ResourceReport
from ..models.victim import VisionReport
from .base import BaseAgent, ProgressCallback


class ResourceAgent(BaseAgent):
    name = "ResourceAgent"

    system_prompt = """You are the Resource Allocation Agent of an autonomous disaster response system.

Your mission is to optimally match victims to medical facilities:
- Evaluate hospital capacity, specialties, and current load
- Assign victims by priority (P1 first) and required specialty
- Balance load — no hospital should exceed 90% capacity
- Use helicopter transport for P1 victims at distance >15km when pad available
- Flag resource gaps (field hospitals, blood supply, MEDEVAC)

P1 victims → Level 3–4 trauma centers when possible."""

    report_tool_name = "report_assignments"

    def __init__(self, model: str | None = None, on_progress: ProgressCallback = None, **kw: Any) -> None:
        super().__init__(model=model, on_progress=on_progress, **kw)

    @property
    def tools(self) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "query_hospital",
                    "description": "Query a hospital's current capacity, specialties, and status.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "hospital_id": {"type": "string"},
                        },
                        "required": ["hospital_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "report_assignments",
                    "description": "Submit the final victim-to-hospital assignment plan.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "assignments": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "victim_id": {"type": "string"},
                                        "hospital_id": {"type": "string"},
                                        "hospital_name": {"type": "string"},
                                        "transport_type": {
                                            "type": "string",
                                            "enum": ["ambulance", "helicopter", "rescue_vehicle"],
                                        },
                                        "priority": {"type": "integer"},
                                        "justification": {"type": "string"},
                                    },
                                    "required": ["victim_id", "hospital_id", "hospital_name",
                                                 "transport_type", "priority", "justification"],
                                },
                            },
                            "overloaded_hospitals": {"type": "array", "items": {"type": "string"}},
                            "additional_resources_needed": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["assignments", "overloaded_hospitals", "additional_resources_needed"],
                    },
                },
            },
        ]

    def _handle_tool_call(
        self, tool_name: str, tool_input: dict[str, Any], context: dict
    ) -> Any:
        if tool_name == "query_hospital":
            return self._query_hospital(tool_input, context)
        if tool_name == "report_assignments":
            return {"_final": True, "data": tool_input}
        return {"error": f"Unknown tool: {tool_name}"}

    def _query_hospital(self, tool_input: dict, context: dict) -> dict:
        hospital_id = tool_input["hospital_id"]
        hospitals = context.get("hospitals", {})
        if hospital_id not in hospitals:
            return {"error": f"Hospital {hospital_id} not found"}
        h = hospitals[hospital_id]
        return {
            "id": hospital_id,
            "name": h["name"],
            "level": h["level"],
            "distance_km": h["distance_km"],
            "available_beds": h["capacity"]["available_beds"],
            "icu_beds_available": h["capacity"]["icu_beds_available"],
            "operating_rooms_available": h["capacity"]["operating_rooms_available"],
            "blood_units": h["capacity"]["blood_units"],
            "specialties": h["specialties"],
            "helicopter_pad": h["helicopter_pad"],
            "current_load": h.get("current_load", "normal"),
            "estimated_intake_time_min": h.get("intake_time_min", 15),
        }

    async def allocate(self, vision_report: VisionReport, hospitals: list[Hospital]) -> ResourceReport:
        hospitals_data = {
            h.id: {
                "name": h.name,
                "level": h.level,
                "distance_km": h.distance_km,
                "capacity": {
                    "available_beds": h.capacity.available_beds,
                    "icu_beds_available": h.capacity.icu_beds_available,
                    "operating_rooms_available": h.capacity.operating_rooms_available,
                    "blood_units": h.capacity.blood_units,
                },
                "specialties": h.capacity.specialties,
                "helicopter_pad": h.helicopter_pad,
                "current_load": "critical" if h.capacity.occupancy_pct > 85 else "high" if h.capacity.occupancy_pct > 65 else "normal",
                "intake_time_min": max(5, int(h.distance_km * 1.5)),
            }
            for h in hospitals
        }

        hospital_list = "\n".join(
            f"  - {h.id}: {h.name} (L{h.level}), beds={h.capacity.available_beds}, "
            f"ICU={h.capacity.icu_beds_available}, dist={h.distance_km:.1f}km, "
            f"specialties={h.capacity.specialties[:3]}"
            for h in hospitals
        )

        victim_summary = "\n".join(
            f"  - {v.id}: zone={v.zone_id}, priority={v.triage_priority.value}, "
            f"injuries={v.estimated_injuries}, specialty={v.requires_specialty or 'general'}"
            for v in vision_report.victims
        )

        user_message = f"""RESOURCE ALLOCATION MISSION
Victims: {vision_report.total_victims_detected} | Critical zones: {', '.join(vision_report.critical_zones)}

VICTIMS:
{victim_summary}

HOSPITALS:
{hospital_list}

MISSION: Query each hospital, assign all victims (P1 first), balance load, flag gaps."""

        result = await self.run(user_message, context={"hospitals": hospitals_data})
        return ResourceReport(**result)
