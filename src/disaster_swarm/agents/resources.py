from __future__ import annotations

from typing import Any

from ..models.hospital import Hospital, ResourceReport
from ..models.victim import VisionReport
from .base import BaseAgent


class ResourceAgent(BaseAgent):
    name = "ResourceAgent"

    system_prompt = """You are the Resource Allocation Agent of an autonomous disaster response system.

Your mission is to optimally match victims to medical facilities and coordinate all medical resources:
- Evaluate available hospital capacity, specialties, and current load
- Triage victims by priority (P1 first) and required medical specialty
- Assign each victim to the best available hospital balancing:
  * Victim severity and survival window
  * Hospital specialty match (trauma surgery, neurology, orthopedics, burns, pediatrics)
  * Hospital capacity and current occupancy
  * Transport time to hospital
- Identify resource gaps and request additional support when needed

P1 victims must be assigned to Level 3-4 trauma centers when possible.
Distribute load across hospitals to prevent any single facility from being overwhelmed.
Flag if additional medical resources (field hospitals, MEDEVAC, blood supplies) are needed."""

    @property
    def tools(self) -> list[dict]:
        return [
            {
                "name": "query_hospital",
                "description": "Query a hospital's current capacity, specialties, and status.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "hospital_id": {"type": "string"},
                    },
                    "required": ["hospital_id"],
                },
            },
            {
                "name": "report_assignments",
                "description": "Submit the final victim-to-hospital assignment plan.",
                "input_schema": {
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
                                    "priority": {
                                        "type": "integer",
                                        "description": "Dispatch priority order (1=first)",
                                    },
                                    "justification": {"type": "string"},
                                },
                                "required": [
                                    "victim_id",
                                    "hospital_id",
                                    "hospital_name",
                                    "transport_type",
                                    "priority",
                                    "justification",
                                ],
                            },
                        },
                        "overloaded_hospitals": {"type": "array", "items": {"type": "string"}},
                        "additional_resources_needed": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "required": [
                        "assignments",
                        "overloaded_hospitals",
                        "additional_resources_needed",
                    ],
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
            return {"error": f"Hospital {hospital_id} not found in registry"}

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

    async def allocate(
        self, vision_report: VisionReport, hospitals: list[Hospital]
    ) -> ResourceReport:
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
            f"  - {h.id}: {h.name} (Level {h.level}), "
            f"{h.capacity.available_beds} beds, ICU={h.capacity.icu_beds_available}, "
            f"OR={h.capacity.operating_rooms_available}, "
            f"dist={h.distance_km:.1f}km, "
            f"specialties={h.capacity.specialties[:3]}"
            for h in hospitals
        )

        victim_summary = "\n".join(
            f"  - {v.id}: zone={v.zone_id}, priority={v.triage_priority.value}, "
            f"injuries={v.estimated_injuries}, "
            f"specialty_needed={v.requires_specialty or 'general'}, "
            f"extraction={v.extraction_difficulty.value}"
            for v in vision_report.victims
        )

        user_message = f"""RESOURCE ALLOCATION MISSION
Total victims requiring medical attention: {vision_report.total_victims_detected}
Critical zones: {', '.join(vision_report.critical_zones)}

VICTIM MANIFEST:
{victim_summary}

AVAILABLE MEDICAL FACILITIES:
{hospital_list}

MISSION:
1. Query each hospital to confirm current status
2. Assign each victim to the optimal hospital (P1 victims first)
3. Balance load across facilities — no hospital should exceed 90% capacity
4. Use helicopter transport for P1 victims at distance > 15km if pad available
5. Flag any critical resource gaps (beds, blood, specialties)
6. Submit the complete assignment plan"""

        result = await self.run(user_message, context={"hospitals": hospitals_data})
        return ResourceReport(**result)
