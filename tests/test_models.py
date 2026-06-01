from __future__ import annotations

import pytest

from disaster_swarm.models import (
    Coordinates,
    DisasterType,
    SeverityLevel,
)


def test_coordinates_distance():
    bogota = Coordinates(lat=4.7110, lon=-74.0721)
    medellin = Coordinates(lat=6.2442, lon=-75.5812)
    dist = bogota.distance_km(medellin)
    assert 230 < dist < 260


def test_coordinates_distance_same_point():
    point = Coordinates(lat=4.0, lon=-74.0)
    assert point.distance_km(point) == pytest.approx(0.0, abs=0.01)


def test_disaster_event_total_trapped(bogota_event):
    total = bogota_event.total_estimated_trapped
    zone_sum = sum(z.estimated_trapped for z in bogota_event.affected_zones)
    assert total == zone_sum
    assert total > 0


def test_disaster_event_critical_zones(bogota_event):
    critical = bogota_event.critical_zones
    assert len(critical) > 0
    assert all(z.severity == SeverityLevel.CRITICAL for z in critical)


def test_bogota_scenario_structure(bogota_event, bogota_hospitals):
    assert bogota_event.disaster_type == DisasterType.EARTHQUAKE
    assert bogota_event.magnitude == pytest.approx(6.8)
    assert len(bogota_event.affected_zones) == 5
    assert len(bogota_hospitals) == 5


def test_hospital_occupancy(bogota_hospitals):
    for h in bogota_hospitals:
        occ = h.capacity.occupancy_pct
        assert 0 <= occ <= 100


def test_all_hospitals_have_specialties(bogota_hospitals):
    for h in bogota_hospitals:
        assert len(h.capacity.specialties) > 0


def test_affected_zones_have_valid_severity(bogota_event):
    for zone in bogota_event.affected_zones:
        assert zone.severity in SeverityLevel
        assert 0 <= zone.structure_collapse_pct <= 100
        assert zone.estimated_trapped >= 0
