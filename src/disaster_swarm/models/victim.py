from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, Field

from .disaster import Coordinates


class TriagePriority(str, Enum):
    P1 = "P1"  # Immediate - life-threatening, saveable
    P2 = "P2"  # Delayed - serious but stable
    P3 = "P3"  # Minor - walking wounded
    P4 = "P4"  # Expectant - critical, unlikely to survive


class ExtractionDifficulty(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"


class Hazard(BaseModel):
    type: str
    zone_id: str
    severity: str
    description: str = ""


class Victim(BaseModel):
    id: str
    zone_id: str
    coordinates: Coordinates
    triage_priority: TriagePriority
    estimated_injuries: List[str]
    extraction_difficulty: ExtractionDifficulty
    requires_specialty: str | None = None
    notes: str = ""


class VisionReport(BaseModel):
    total_victims_detected: int
    critical_zones: List[str]
    victims: List[Victim]
    hazards: List[Hazard]
    scan_coverage_pct: float = 100.0
    confidence_score: float = Field(default=0.85, ge=0, le=1)
    summary: str = ""
