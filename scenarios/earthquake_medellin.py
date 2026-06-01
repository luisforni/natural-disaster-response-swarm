#!/usr/bin/env python3
"""Earthquake scenario — Medellín, Colombia (magnitude 6.2)."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dotenv import load_dotenv

load_dotenv()

from disaster_swarm.cli import run

if __name__ == "__main__":
    asyncio.run(run("medellin"))
