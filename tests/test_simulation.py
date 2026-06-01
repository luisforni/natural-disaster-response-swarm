from __future__ import annotations

from disaster_swarm.models.disaster import DisasterType, SeverityLevel
from disaster_swarm.simulation import ScenarioGenerator


def test_bogota_scenario_is_reproducible():
    gen1 = ScenarioGenerator(seed=99)
    gen2 = ScenarioGenerator(seed=99)
    event1, hospitals1 = gen1.earthquake_bogota()
    event2, hospitals2 = gen2.earthquake_bogota()

    assert event1.disaster_type == event2.disaster_type
    assert event1.magnitude == event2.magnitude
    assert len(hospitals1) == len(hospitals2)


def test_medellin_scenario_structure():
    gen = ScenarioGenerator(seed=1)
    event, hospitals = gen.earthquake_medellin()

    assert event.disaster_type == DisasterType.EARTHQUAKE
    assert len(event.affected_zones) == 3
    assert len(hospitals) == 3
    assert all(h.capacity.available_beds > 0 for h in hospitals)


def test_hospitals_have_positive_capacity():
    gen = ScenarioGenerator()
    _, hospitals = gen.earthquake_bogota()

    for h in hospitals:
        assert h.capacity.total_beds > 0
        assert 0 <= h.capacity.available_beds <= h.capacity.total_beds
        assert h.capacity.icu_beds_available >= 0
        assert h.level in range(1, 5)


def test_zones_have_required_fields():
    gen = ScenarioGenerator()
    event, _ = gen.earthquake_bogota()

    for zone in event.affected_zones:
        assert zone.id
        assert zone.name
        assert -90 <= zone.center.lat <= 90
        assert -180 <= zone.center.lon <= 180
        assert zone.radius_km > 0
        assert zone.estimated_trapped >= 0


def test_scenario_has_critical_and_inaccessible_zones():
    gen = ScenarioGenerator()
    event, _ = gen.earthquake_bogota()

    has_critical = any(z.severity == SeverityLevel.CRITICAL for z in event.affected_zones)
    has_inaccessible = any(not z.accessible_by_road for z in event.affected_zones)

    assert has_critical, "Scenario must have at least one critical zone"
    assert has_inaccessible, "Scenario must have at least one road-inaccessible zone"
