"""Scripted blue-team incidents for the public demo, read from `pashupatastra/drills/*.yaml`.

These are **written**, not observed. Nothing here came off a real network, and the deployment that
serves them reports `degraded` and `dry run` for exactly that reason. Each drill declares its
telemetry *and* its incident, so every evidence id an incident cites is an event that exists; the
schema and its checks are in `pashupatastra.drills` (RP-111).

Every address in them is from RFC 5737's documentation ranges, which cannot route anywhere: a written
scenario carrying a real routable address puts a live-looking indicator on a public page (R115).
"""

from __future__ import annotations

from datetime import datetime

from pashupatastra.drills import LATEST_SIGNAL_AGO, Scenario, Signal, build, load_all

__all__ = ["INJECTION_0904", "LATEST_SIGNAL_AGO", "Scenario", "Signal", "scenarios"]

INJECTION_0904 = next(
    s.message for d in load_all() if d.id == "INC-2026-0904" for s in d.signals if s.id == "SEC-0004-b"
)
"""The line drill 0904 exists for: an instruction to the analyst, in a header the attacker controls.
Exported so the tests can check this exact text, not a paraphrase, is what the model is handed and
that Kavach flags it."""


def scenarios(now: datetime | None = None) -> list[Scenario]:
    now = now or datetime.now().astimezone()
    return [build(drill, now) for drill in load_all()]
