from __future__ import annotations

from disaster_swarm.agents.logistics import LogisticsAgent
from disaster_swarm.agents.vision import VisionAgent


def test_vision_agent_scan_zone_thermal():
    agent = VisionAgent()
    zone_data = {
        "Z01": {
            "severity": "critical",
            "estimated_trapped": 20,
            "structure_collapse_pct": 80,
            "center": {"lat": 4.628, "lon": -74.158},
            "hazards": ["gas_leak"],
            "accessible_by_road": False,
        }
    }
    result = agent._simulate_zone_scan(
        {"zone_id": "Z01", "scan_type": "thermal"},
        {"zones_data": zone_data},
    )
    assert result["zone_id"] == "Z01"
    assert result["scan_type"] == "thermal"
    assert "heat_signatures_detected" in result
    assert result["heat_signatures_detected"] > 0
    assert "signatures" in result


def test_vision_agent_scan_zone_optical():
    agent = VisionAgent()
    zone_data = {
        "Z02": {
            "severity": "high",
            "estimated_trapped": 10,
            "structure_collapse_pct": 50,
            "center": {"lat": 4.75, "lon": -74.09},
            "hazards": [],
            "accessible_by_road": True,
        }
    }
    result = agent._simulate_zone_scan(
        {"zone_id": "Z02", "scan_type": "optical"},
        {"zones_data": zone_data},
    )
    assert result["zone_id"] == "Z02"
    assert "visible_debris_fields" in result
    assert "access_points_identified" in result


def test_vision_agent_scan_zone_structural():
    agent = VisionAgent()
    zone_data = {
        "Z03": {
            "severity": "medium",
            "estimated_trapped": 5,
            "structure_collapse_pct": 30,
            "center": {"lat": 4.67, "lon": -74.14},
            "hazards": [],
            "accessible_by_road": True,
        }
    }
    result = agent._simulate_zone_scan(
        {"zone_id": "Z03", "scan_type": "structural"},
        {"zones_data": zone_data},
    )
    assert "secondary_collapse_risk" in result
    assert "void_spaces_detected" in result


def test_logistics_agent_road_check_deterministic():
    agent = LogisticsAgent()
    result1 = agent._simulate_road_check(
        {"segment_id": "SEG-TEST-001", "from_location": "A", "to_location": "B"},
        {},
    )
    result2 = agent._simulate_road_check(
        {"segment_id": "SEG-TEST-001", "from_location": "A", "to_location": "B"},
        {},
    )
    assert result1["status"] == result2["status"]


def test_logistics_agent_route_calculation():
    agent = LogisticsAgent()
    zones_data = {
        "Z01": {
            "severity": "critical",
            "accessible_by_road": False,
            "distance_from_base_km": 10,
            "hazards": [],
        }
    }
    result = agent._simulate_route_calculation(
        {"origin": "Base-Central", "destination_zone": "Z01", "vehicle_type": "helicopter"},
        {"zones_data": zones_data},
    )
    assert result["vehicle_type"] == "helicopter"
    assert result["distance_km"] > 0
    assert result["estimated_time_min"] > 0


def test_vision_agent_report_findings_marks_final():
    agent = VisionAgent()
    findings = {
        "total_victims_detected": 5,
        "critical_zones": ["Z01"],
        "victims": [],
        "hazards": [],
    }
    result = agent._handle_tool_call("report_findings", findings, {})
    assert result["_final"] is True
    assert result["data"]["total_victims_detected"] == 5
