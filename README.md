# Disaster Response Swarm

Multi-agent autonomous system for coordinating disaster response during the critical first hours of a natural catastrophe (earthquakes, floods).

## Architecture

Three specialized AI agents work concurrently under a central orchestrator to process chaotic multi-source data and generate a unified action plan:

```
DisasterEvent
      │
      ├──────────────────────────────────────────┐
      │                                          │
      ▼                                          ▼
┌─────────────┐                        ┌─────────────────┐
│VisionAgent  │                        │LogisticsAgent   │
│             │                        │                 │
│ · Satellite │                        │ · Road network  │
│   imagery   │                        │   assessment    │
│ · Thermal   │                        │ · Route calc.   │
│   detection │                        │ · Staging areas │
│ · Triage    │                        │ · Vehicle       │
│   priority  │                        │   routing       │
└──────┬──────┘                        └────────┬────────┘
       │ VisionReport                           │
       │ (victim manifest)                      │ LogisticsReport
       │                                        │
       ▼                                        │
┌─────────────────┐                            │
│ResourceAgent    │                            │
│                 │                            │
│ · Hospital cap. │◄───────────────────────────┘
│ · Triage match  │
│ · Transport     │
│   assignment    │
└────────┬────────┘
         │ ResourceReport
         ▼
  ┌─────────────┐
  │  SwarmResp  │  ← Unified action plan
  └─────────────┘
```

**Phase 1** — VisionAgent and LogisticsAgent run concurrently as soon as the disaster event arrives.  
**Phase 2** — ResourceAgent uses the VisionAgent's victim manifest to make optimal hospital assignments.

### Agents

| Agent | Mission | Tools |
|-------|---------|-------|
| **VisionAgent** | Processes drone and satellite feeds. Maps collapsed zones, locates trapped victims with thermal imaging, assigns P1–P4 triage priority. | `scan_zone`, `report_findings` |
| **LogisticsAgent** | Assesses road network damage, calculates optimal rescue routes per vehicle type, identifies forward staging areas. | `check_road_segment`, `calculate_route`, `report_routes` |
| **ResourceAgent** | Queries hospital capacity and specialties, matches victims to optimal facilities, balances load, flags resource gaps. | `query_hospital`, `report_assignments` |

Each agent uses Claude with **prompt caching** on its system prompt for efficiency under sustained operations.

## Installation

```bash
git clone https://github.com/luisforni/natural-disaster-response-swarm
cd natural-disaster-response-swarm

python -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
```

## Configuration

```bash
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY
```

## Usage

```bash
# Bogotá earthquake (magnitude 6.8) — 5 zones, 127 estimated trapped
disaster-swarm bogota

# Medellín earthquake (magnitude 6.2) — 3 zones, 52 estimated trapped
disaster-swarm medellin

# Or run scenarios directly
python scenarios/earthquake_bogota.py
python scenarios/earthquake_medellin.py
```

### Example output

```
DISASTER EVENT — EARTHQUAKE
────────────────────────────────────────────────────
Event ID    EQ-BOG-A4F2C8B1
Type        EARTHQUAKE
Magnitude   6.8
Epicenter   4.648600, -74.117200
Trapped     127

Affected Zones:
Zone  Name                       Severity   Collapse  Trapped  Road
Z01   Kennedy — Residencial       CRITICAL     78%       34     NO
Z05   Bosa — Barrio informal      CRITICAL     85%       41     NO
Z03   Fontibón — Industrial       HIGH         45%       22    YES
...

Deploying swarm agents...
  Phase 1: VisionAgent + LogisticsAgent (concurrent)
  Phase 2: ResourceAgent (uses vision output)

SWARM RESPONSE COMPLETE — 18.4s
───────────────────────────────────
Victims located        34
Routes planned         12
Hospital assignments   34
VisionAgent            OK (9.2s)
LogisticsAgent         OK (8.7s)
ResourceAgent          OK (6.1s)
```

## Tests

```bash
# Unit tests (no API key required)
pytest tests/test_models.py tests/test_agents_unit.py tests/test_simulation.py -v

# All tests (requires ANTHROPIC_API_KEY)
pytest -v
```

## Innovation

Traditional disaster coordination relies on human operators manually aggregating radio calls, maps, and hospital status boards under extreme stress — a process that takes 2–4 hours and introduces critical errors.

This system acts as an **autonomous crisis nerve center**:

- **Parallel processing** — Three agents work simultaneously on different data streams
- **Structured reasoning** — Each agent uses tool-use loops to query simulated sensor networks and produce structured reports
- **Triage intelligence** — The Vision Agent understands survival windows and injury patterns to assign P1–P4 priority
- **Load balancing** — The Resource Agent prevents hospital overload by distributing victims across facilities based on specialty match and capacity
- **Prompt caching** — System prompts are cached across the sustained response cycle for efficiency

Response time from event detection to complete action plan: **under 30 seconds** vs. 2–4 hours for traditional manual coordination.

## Project Structure

```
src/disaster_swarm/
├── agents/
│   ├── base.py          # Async agent base class with tool-use loop
│   ├── vision.py        # Satellite/drone imagery analysis
│   ├── logistics.py     # Route planning and road assessment
│   └── resources.py     # Hospital matching and resource allocation
├── core/
│   └── orchestrator.py  # Concurrent agent coordination
├── models/
│   ├── disaster.py      # DisasterEvent, AffectedZone
│   ├── victim.py        # Victim, TriagePriority, VisionReport
│   ├── hospital.py      # Hospital, HospitalCapacity, ResourceReport
│   └── route.py         # Route, LogisticsReport
├── simulation/
│   └── generator.py     # Realistic Latin American city scenarios
└── ui/
    └── dashboard.py     # Rich terminal dashboard
```

## License

MIT
