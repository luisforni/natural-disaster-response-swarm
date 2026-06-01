from __future__ import annotations

import pytest

from disaster_swarm.simulation import ScenarioGenerator


@pytest.fixture(scope="session")
def bogota_scenario():
    gen = ScenarioGenerator(seed=42)
    return gen.earthquake_bogota()


@pytest.fixture(scope="session")
def medellin_scenario():
    gen = ScenarioGenerator(seed=42)
    return gen.earthquake_medellin()


@pytest.fixture
def bogota_event(bogota_scenario):
    event, _ = bogota_scenario
    return event


@pytest.fixture
def bogota_hospitals(bogota_scenario):
    _, hospitals = bogota_scenario
    return hospitals
