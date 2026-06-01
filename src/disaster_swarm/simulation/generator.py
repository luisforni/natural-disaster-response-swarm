from __future__ import annotations

import random
from datetime import datetime, timezone
from uuid import uuid4

from ..models.disaster import AffectedZone, Coordinates, DisasterEvent, DisasterType, SeverityLevel
from ..models.hospital import Hospital, HospitalCapacity


class ScenarioGenerator:
    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)

    def earthquake_bogota(self) -> tuple[DisasterEvent, list[Hospital]]:
        epicenter = Coordinates(lat=4.6486, lon=-74.1172)

        zones = [
            AffectedZone(
                id="Z01",
                name="Kennedy — Edificios residenciales",
                center=Coordinates(lat=4.6280, lon=-74.1580),
                radius_km=1.8,
                severity=SeverityLevel.CRITICAL,
                structure_collapse_pct=78,
                estimated_trapped=34,
                hazards=["gas_leak", "partial_collapse", "fire"],
                accessible_by_road=False,
            ),
            AffectedZone(
                id="Z02",
                name="Suba — Zona comercial",
                center=Coordinates(lat=4.7532, lon=-74.0929),
                radius_km=1.2,
                severity=SeverityLevel.HIGH,
                structure_collapse_pct=52,
                estimated_trapped=18,
                hazards=["structural_instability", "crowd"],
                accessible_by_road=True,
            ),
            AffectedZone(
                id="Z03",
                name="Fontibón — Área industrial",
                center=Coordinates(lat=4.6697, lon=-74.1468),
                radius_km=2.1,
                severity=SeverityLevel.HIGH,
                structure_collapse_pct=45,
                estimated_trapped=22,
                hazards=["chemical_spill", "heavy_machinery_collapse"],
                accessible_by_road=True,
            ),
            AffectedZone(
                id="Z04",
                name="La Candelaria — Centro histórico",
                center=Coordinates(lat=4.5981, lon=-74.0761),
                radius_km=0.9,
                severity=SeverityLevel.MEDIUM,
                structure_collapse_pct=35,
                estimated_trapped=12,
                hazards=["heritage_buildings", "narrow_streets"],
                accessible_by_road=True,
            ),
            AffectedZone(
                id="Z05",
                name="Bosa — Barrio informal",
                center=Coordinates(lat=4.5797, lon=-74.1975),
                radius_km=1.5,
                severity=SeverityLevel.CRITICAL,
                structure_collapse_pct=85,
                estimated_trapped=41,
                hazards=["unstable_terrain", "no_formal_roads", "gas_leak"],
                accessible_by_road=False,
            ),
        ]

        event = DisasterEvent(
            id=f"EQ-BOG-{uuid4().hex[:8].upper()}",
            disaster_type=DisasterType.EARTHQUAKE,
            magnitude=6.8,
            epicenter=epicenter,
            timestamp=datetime.now(timezone.utc),
            affected_zones=zones,
            description=(
                "Sismo de magnitud 6.8 con epicentro en la sabana de Bogotá. "
                "Profundidad estimada de 10km. Múltiples colapsos estructurales "
                "reportados en zonas residenciales e industriales."
            ),
        )

        hospitals = self._bogota_hospitals(epicenter)
        return event, hospitals

    def earthquake_medellin(self) -> tuple[DisasterEvent, list[Hospital]]:
        epicenter = Coordinates(lat=6.2182, lon=-75.5748)

        zones = [
            AffectedZone(
                id="Z01",
                name="Commune 13 — Zona de ladera",
                center=Coordinates(lat=6.2464, lon=-75.6095),
                radius_km=1.4,
                severity=SeverityLevel.CRITICAL,
                structure_collapse_pct=82,
                estimated_trapped=28,
                hazards=["landslide_risk", "informal_construction", "gas_leak"],
                accessible_by_road=False,
            ),
            AffectedZone(
                id="Z02",
                name="El Poblado — Zona residencial alta",
                center=Coordinates(lat=6.2100, lon=-75.5700),
                radius_km=1.0,
                severity=SeverityLevel.HIGH,
                structure_collapse_pct=40,
                estimated_trapped=15,
                hazards=["building_collapse"],
                accessible_by_road=True,
            ),
            AffectedZone(
                id="Z03",
                name="Bello — Área metropolitana norte",
                center=Coordinates(lat=6.3392, lon=-75.5578),
                radius_km=1.7,
                severity=SeverityLevel.MEDIUM,
                structure_collapse_pct=30,
                estimated_trapped=9,
                hazards=["traffic_obstruction"],
                accessible_by_road=True,
            ),
        ]

        event = DisasterEvent(
            id=f"EQ-MDE-{uuid4().hex[:8].upper()}",
            disaster_type=DisasterType.EARTHQUAKE,
            magnitude=6.2,
            epicenter=epicenter,
            timestamp=datetime.now(timezone.utc),
            affected_zones=zones,
            description=(
                "Sismo de magnitud 6.2 con epicentro en el Valle de Aburrá. "
                "Deslizamientos activos en laderas de la Commune 13. "
                "Metro de Medellín suspendido por daños estructurales."
            ),
        )

        hospitals = self._medellin_hospitals(epicenter)
        return event, hospitals

    def _bogota_hospitals(self, epicenter: Coordinates) -> list[Hospital]:
        return [
            Hospital(
                id="HB01",
                name="Hospital Universitario Nacional",
                coordinates=Coordinates(lat=4.6366, lon=-74.0836),
                level=4,
                helicopter_pad=True,
                distance_km=epicenter.distance_km(Coordinates(lat=4.6366, lon=-74.0836)),
                capacity=HospitalCapacity(
                    total_beds=420,
                    available_beds=87,
                    icu_beds_available=12,
                    operating_rooms_available=4,
                    blood_units=95,
                    specialties=["trauma", "neurosurgery", "orthopedics", "burns", "pediatrics", "cardiology"],
                ),
            ),
            Hospital(
                id="HB02",
                name="Hospital Simón Bolívar",
                coordinates=Coordinates(lat=4.7071, lon=-74.0603),
                level=3,
                helicopter_pad=True,
                distance_km=epicenter.distance_km(Coordinates(lat=4.7071, lon=-74.0603)),
                capacity=HospitalCapacity(
                    total_beds=320,
                    available_beds=54,
                    icu_beds_available=8,
                    operating_rooms_available=3,
                    blood_units=60,
                    specialties=["trauma", "orthopedics", "general_surgery", "burns"],
                ),
            ),
            Hospital(
                id="HB03",
                name="Hospital El Tunal",
                coordinates=Coordinates(lat=4.5595, lon=-74.1266),
                level=3,
                helicopter_pad=False,
                distance_km=epicenter.distance_km(Coordinates(lat=4.5595, lon=-74.1266)),
                capacity=HospitalCapacity(
                    total_beds=280,
                    available_beds=71,
                    icu_beds_available=6,
                    operating_rooms_available=2,
                    blood_units=45,
                    specialties=["general_surgery", "orthopedics", "pediatrics"],
                ),
            ),
            Hospital(
                id="HB04",
                name="Clínica Shaio",
                coordinates=Coordinates(lat=4.7225, lon=-74.0872),
                level=4,
                helicopter_pad=True,
                distance_km=epicenter.distance_km(Coordinates(lat=4.7225, lon=-74.0872)),
                capacity=HospitalCapacity(
                    total_beds=180,
                    available_beds=28,
                    icu_beds_available=5,
                    operating_rooms_available=2,
                    blood_units=40,
                    specialties=["cardiology", "neurosurgery", "vascular_surgery"],
                ),
            ),
            Hospital(
                id="HB05",
                name="Hospital de Fontibón",
                coordinates=Coordinates(lat=4.6724, lon=-74.1452),
                level=2,
                helicopter_pad=False,
                distance_km=epicenter.distance_km(Coordinates(lat=4.6724, lon=-74.1452)),
                capacity=HospitalCapacity(
                    total_beds=120,
                    available_beds=43,
                    icu_beds_available=2,
                    operating_rooms_available=1,
                    blood_units=20,
                    specialties=["emergency", "general_surgery"],
                ),
            ),
        ]

    def _medellin_hospitals(self, epicenter: Coordinates) -> list[Hospital]:
        return [
            Hospital(
                id="HM01",
                name="Hospital General de Medellín",
                coordinates=Coordinates(lat=6.2518, lon=-75.5636),
                level=4,
                helicopter_pad=True,
                distance_km=epicenter.distance_km(Coordinates(lat=6.2518, lon=-75.5636)),
                capacity=HospitalCapacity(
                    total_beds=380,
                    available_beds=72,
                    icu_beds_available=10,
                    operating_rooms_available=5,
                    blood_units=80,
                    specialties=["trauma", "neurosurgery", "orthopedics", "pediatrics"],
                ),
            ),
            Hospital(
                id="HM02",
                name="Clínica Las Américas",
                coordinates=Coordinates(lat=6.2350, lon=-75.6005),
                level=3,
                helicopter_pad=True,
                distance_km=epicenter.distance_km(Coordinates(lat=6.2350, lon=-75.6005)),
                capacity=HospitalCapacity(
                    total_beds=200,
                    available_beds=45,
                    icu_beds_available=8,
                    operating_rooms_available=3,
                    blood_units=50,
                    specialties=["trauma", "general_surgery", "orthopedics"],
                ),
            ),
            Hospital(
                id="HM03",
                name="Hospital Pablo Tobón Uribe",
                coordinates=Coordinates(lat=6.2488, lon=-75.5721),
                level=3,
                helicopter_pad=False,
                distance_km=epicenter.distance_km(Coordinates(lat=6.2488, lon=-75.5721)),
                capacity=HospitalCapacity(
                    total_beds=150,
                    available_beds=38,
                    icu_beds_available=4,
                    operating_rooms_available=2,
                    blood_units=35,
                    specialties=["oncology", "cardiology", "general_surgery"],
                ),
            ),
        ]
