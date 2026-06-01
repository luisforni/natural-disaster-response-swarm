from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from .disaster import Coordinates


class HospitalCapacity(BaseModel):
    total_beds: int
    available_beds: int
    icu_beds_available: int
    operating_rooms_available: int
    blood_units: int
    specialties: List[str]

    @property
    def occupancy_pct(self) -> float:
        if self.total_beds == 0:
            return 0.0
        return ((self.total_beds - self.available_beds) / self.total_beds) * 100


class Hospital(BaseModel):
    id: str
    name: str
    coordinates: Coordinates
    capacity: HospitalCapacity
    level: int = Field(..., ge=1, le=4, description="Hospital level 1=basic, 4=trauma center")
    helicopter_pad: bool = False
    distance_km: float = 0.0


class VictimAssignment(BaseModel):
    victim_id: str
    hospital_id: str
    hospital_name: str
    transport_type: str
    priority: int = Field(..., ge=1)
    justification: str


class ResourceReport(BaseModel):
    assignments: List[VictimAssignment]
    overloaded_hospitals: List[str]
    additional_resources_needed: List[str]
    summary: str = ""
