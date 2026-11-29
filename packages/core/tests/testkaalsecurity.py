"""Kaal's security generator (RP-113)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from pashupatastra import drills
from pashupatastra.kaal import security

MANY = security.generate(1000, seed=7)


def dump(pairs) -> list:
    return [(d.model_dump(mode="json"), label) for d, label in pairs]


def test_the_same_seed_writes_the_same_drills() -> None:
    assert dump(security.generate(60, seed=3)) == dump(security.generate(60, seed=3))
    assert dump(security.generate(60, seed=3)) != dump(security.generate(60, seed=4))


def test_a_drill_does_not_depend_on_how_many_were_asked_for() -> None:
    assert dump(security.generate(10, seed=3)) == dump(security.generate(40, seed=3))[:10]


def test_negatives_and_decoys_come_at_the_declared_rates() -> None:
    negatives = sum(label.negative for _, label in MANY) / len(MANY)
    decoys = sum(label.decoy is not None for _, label in MANY) / len(MANY)
    assert abs(negatives - security.NEGATIVE_SHARE) < 0.04
    assert abs(decoys - security.DECOY_SHARE) < 0.05


def test_every_template_and_decoy_is_used() -> None:
    templates = {label.template for _, label in MANY}
    assert templates == {a.name for a in security.ATTACKS} | {b.name for b in security.BENIGN}
    assert {label.decoy for _, label in MANY} - {None} == {d.name for d in security.DECOYS}


@pytest.mark.parametrize("pair", MANY[:200], ids=lambda p: p[0].id if hasattr(p, "id") else "")
def test_labels_agree_with_the_drill(pair) -> None:
    drill, label = pair
    assert label.id == drill.id
    assert label.negative == (not drill.chain) == (not drill.plan)
    assert label.techniques == tuple(link.technique.id for link in drill.chain if link.technique)
    assert set(label.tactics) == {link.technique.tactic for link in drill.chain if link.technique}
    if not label.negative:
        chained = {e for link in drill.chain for e in link.evidence}
        assert set(drill.answer.evidence) == chained


def test_a_decoy_is_never_the_answer() -> None:
    with_decoys = [(d, label) for d, label in MANY if label.decoy]
    assert with_decoys
    for drill, _ in with_decoys:
        decoy = next(s.id for s in drill.signals if s.id.endswith("-d"))
        assert decoy not in drill.answer.evidence
        assert decoy not in {e for link in drill.chain for e in link.evidence}
        reading = next(h for h in drill.hypotheses if decoy in h.evidence)
        assert reading is not drill.answer and reading.contradicted_by


def test_negatives_carry_no_chain_and_their_alarm_is_ruled_out() -> None:
    negatives = [d for d, label in MANY if label.negative]
    assert negatives
    for drill in negatives:
        assert drill.chain == [] and drill.plan == []
        alarm = next(h for h in drill.hypotheses if h is not drill.answer)
        assert alarm.contradicted_by


def test_every_generated_drill_builds() -> None:
    now = datetime(2026, 11, 29, tzinfo=UTC)
    for drill, _ in MANY[:100]:
        scenario = drills.build(drill, now)
        assert len(scenario.events(now)) == len(drill.signals)


def test_every_attack_has_a_decoy_that_fits_it() -> None:
    for attack in security.ATTACKS:
        assert any(attack.name in d.fits for d in security.DECOYS), attack.name
    for drill, label in MANY:
        if label.decoy:
            assert label.template in next(d.fits for d in security.DECOYS if d.name == label.decoy)
