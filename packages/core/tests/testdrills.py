"""Blue Team drills as data (RP-111): the YAML builds exactly what the Python builders did, and the
validator refuses the drills that would break the exercise."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from pashupatastra import drills

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
GOLDEN = json.loads((Path(__file__).parent / "drills-golden.json").read_text(encoding="utf-8"))
"""What the five Python builders produced on 29 Nov 2026, the day they were replaced by YAML."""


def normalise(scenario: drills.Scenario) -> dict:
    incident = scenario.incident.model_dump(mode="json")
    for t in incident["transitions"]:
        t.pop("at")  # the wall-clock time of building, in either version
    return {
        "incident": incident,
        "signals": [{**s.__dict__, "entity": s.entity.model_dump(mode="json"), "severity": str(s.severity)}
                    for s in scenario.signals],
        "access": [e.model_dump(mode="json") for e in scenario.access],
        "events": [e.model_dump(mode="json") for e in scenario.events(NOW)],
    }


def test_the_five_drills_load_from_yaml() -> None:
    assert [d.id for d in drills.load_all()] == sorted(GOLDEN)


@pytest.mark.parametrize("drill", drills.load_all(), ids=lambda d: d.id)
def test_each_drill_builds_exactly_what_the_python_built(drill: drills.Drill) -> None:
    built = json.loads(json.dumps(normalise(drills.build(drill, NOW)), sort_keys=True))
    assert built == GOLDEN[drill.id]


def raw() -> dict:
    return yaml.safe_load(sorted(drills.FOLDER.glob("*.yaml"))[0].read_text(encoding="utf-8"))


def test_a_citation_to_a_missing_signal_is_refused() -> None:
    data = raw()
    data["hypotheses"][0]["evidence"].append("SEC-9999-z")
    with pytest.raises(ValidationError, match="does not contain"):
        drills.Drill.model_validate(data)


def test_an_unregistered_action_is_refused() -> None:
    data = raw()
    data["plan"].append("just_run_it")
    with pytest.raises(ValidationError, match="unregistered"):
        drills.Drill.model_validate(data)


def test_a_drill_needs_a_rival_explanation() -> None:
    data = raw()
    data["hypotheses"] = data["hypotheses"][:1]
    with pytest.raises(ValidationError, match="rival"):
        drills.Drill.model_validate(data)


def test_two_answers_are_refused() -> None:
    data = raw()
    data["hypotheses"][1]["confidence"] = data["hypotheses"][0]["confidence"]
    with pytest.raises(ValidationError, match="two answers"):
        drills.Drill.model_validate(data)


def test_a_routable_address_is_refused() -> None:
    data = raw()
    data["signals"][0]["message"] += " from 8.8.8.8"
    with pytest.raises(ValidationError, match="routable"):
        drills.Drill.model_validate(data)


def test_an_unknown_field_is_refused_rather_than_ignored() -> None:
    data = raw()
    data["answer"] = data["hypotheses"][0]["statement"]
    with pytest.raises(ValidationError):
        drills.Drill.model_validate(data)


@pytest.mark.parametrize("drill", drills.load_all(), ids=lambda d: d.id)
def test_no_signal_states_the_answer(drill: drills.Drill) -> None:
    """Signals are what a player reads; none may simply say the conclusion."""
    for signal in drill.signals:
        assert drill.answer.statement.lower() not in signal.message.lower()
