from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class DisasterType(str, Enum):
    EARTHQUAKE = "earthquake"
    FLOOD = "flood"
    TSUNAMI = "tsunami"
    LANDSLIDE = "landslide"


class SeverityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Coordinates(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)

    def __str__(self) -> str:
        return f"{self.lat:.6f}, {self.lon:.6f}"

    def distance_km(self, other: "Coordinates") -> float:
        import math

        earth_radius_km = 6371.0
        lat1, lon1 = math.radians(self.lat), math.radians(self.lon)
        lat2, lon2 = math.radians(other.lat), math.radians(other.lon)
        dlat, dlon = lat2 - lat1, lon2 - lon1
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        return earth_radius_km * 2 * math.asin(math.sqrt(a))


class AffectedZone(BaseModel):
    id: str
    name: str
    center: Coordinates
    radius_km: float = Field(..., gt=0)
    severity: SeverityLevel
    structure_collapse_pct: float = Field(..., ge=0, le=100)
    estimated_trapped: int = Field(..., ge=0)
    hazards: List[str] = Field(default_factory=list)
    accessible_by_road: bool = True


class DisasterEvent(BaseModel):
    id: str
    disaster_type: DisasterType
    magnitude: float
    epicenter: Coordinates
    timestamp: datetime
    affected_zones: List[AffectedZone]
    description: str
    active: bool = True

    @property
    def total_estimated_trapped(self) -> int:
        return sum(z.estimated_trapped for z in self.affected_zones)

    @property
    def critical_zones(self) -> List[AffectedZone]:
        return [z for z in self.affected_zones if z.severity == SeverityLevel.CRITICAL]
