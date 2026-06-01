from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel


class RouteStatus(str, Enum):
    CLEAR = "clear"
    CAUTION = "caution"
    RESTRICTED = "restricted"


class VehicleType(str, Enum):
    AMBULANCE = "ambulance"
    FIRE_TRUCK = "fire_truck"
    HELICOPTER = "helicopter"
    RESCUE_TEAM = "rescue_team"


class Route(BaseModel):
    id: str
    origin: str
    destination_zone: str
    vehicle_type: VehicleType
    estimated_time_min: int
    distance_km: float
    waypoints: List[str]
    status: RouteStatus
    alternative_available: bool = False


class LogisticsReport(BaseModel):
    routes: List[Route]
    blocked_roads: List[str]
    recommended_staging_areas: List[str]
    summary: str = ""
