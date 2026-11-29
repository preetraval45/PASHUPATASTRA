"""Blue Team drills as data: one YAML file per drill, validated, built into the incident it describes.

A drill is a written incident: the signals it cites, the access paths those signals establish, the
explanations an analyst would weigh, the causal chain and the plan. Until RP-111 each was a Python
function; as data, a scenario author needs no code, and the checks below run on every drill.

What the validator refuses, because each has happened or would quietly break the exercise:

* a citation to a signal the drill does not contain (a reference that resolves to nothing);
* a plan action the registry does not know (rule 2: every action is registered with its risk);
* fewer than two explanations, or no single best one (there is no decision to make, or two answers);
* a routable IP address (written scenarios use RFC 5737's documentation ranges only, R115).
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .events import EntityKind, EntityRef, Event, EventClass, Provenance, SecurityPayload, Severity
from .incidents import (
    AttackTechnique,
    CausalLink,
    Hypothesis,
    Impact,
    Incident,
    IncidentSeverity,
    IncidentState,
    PlanStep,
    Source,
)
from .registry import all_actions
from .registry import get as get_action
from .topology import Edge

FOLDER = Path(__file__).with_name("drills")
LATEST_SIGNAL_AGO = timedelta(minutes=3)
"""How long ago each drill's newest signal appears to have arrived: inside the map's fifteen-minute
severity window, so an open critical incident never sits beside entities that read "no data"."""

DOCUMENTATION_RANGES = tuple(ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"))
IPV4 = re.compile(r"(?<![\d.])(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})(?![\d.])")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SignalSpec(Strict):
    id: str
    entity: str
    """`kind:name`, e.g. `account:j.rivera`."""
    at: float
    """Seconds relative to the drill's other signals; only the intervals matter."""
    detection: str
    message: str
    severity: Severity = Severity.WARNING
    confidence: float = 0.9


class EdgeSpec(Strict):
    source: str
    target: str
    kind: str
    evidence: list[str]
    why: str = ""
    """What in the evidence establishes this path. Authoring notes, never shown to a player."""


class TechniqueSpec(Strict):
    id: str
    name: str
    tactic: str


class HypothesisSpec(Strict):
    statement: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[str]
    contradicted_by: list[str] = []
    mechanism: list[str] = []


class LinkSpec(Strict):
    entity: str
    transition: str
    evidence: list[str]
    technique: TechniqueSpec | None = None


class ImpactSpec(Strict):
    users: int
    services: list[str]
    blast_radius: int


class SourceSpec(Strict):
    title: str
    url: str
    publisher: str = ""
    note: str = ""


class StepSpec(Strict):
    state: IncidentState
    actor: str
    why: str


class Drill(Strict):
    id: str
    title: str
    about: str = ""
    severity: IncidentSeverity
    opened: float
    """Seconds before now that the incident was opened."""
    affected: list[str]
    impact: ImpactSpec
    signals: list[SignalSpec]
    access: list[EdgeSpec] = []
    hypotheses: list[HypothesisSpec]
    chain: list[LinkSpec]
    plan: list[str]
    progress: list[StepSpec]
    simulation_of: str | None = None
    """The real incident this drill is modelled on, if any; its `sources` cite the record."""
    sources: list[SourceSpec] = []

    @model_validator(mode="after")
    def _checks(self) -> Drill:
        ids = [s.id for s in self.signals]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{self.id}: signal ids repeat")
        cited = [e for h in self.hypotheses for e in (*h.evidence, *h.contradicted_by)]
        cited += [e for link in self.chain for e in link.evidence]
        cited += [e for edge in self.access for e in edge.evidence]
        if missing := sorted(set(cited) - set(ids)):
            raise ValueError(f"{self.id}: cites signals it does not contain: {missing}")
        registered = {action.id for action in all_actions()}
        if unknown := [a for a in self.plan if a not in registered]:
            raise ValueError(f"{self.id}: plan names unregistered actions: {unknown}")
        if len(self.hypotheses) < 2:
            raise ValueError(f"{self.id}: needs a rival explanation, or there is no decision to make")
        top = max(h.confidence for h in self.hypotheses)
        if sum(h.confidence == top for h in self.hypotheses) != 1:
            raise ValueError(f"{self.id}: two explanations share the top confidence, so there are two answers")
        for key in (*self.affected, *(s.entity for s in self.signals), *(link.entity for link in self.chain)):
            entity_ref(key)
        for text in self._texts():
            for found in IPV4.findall(text):
                address = ipaddress.ip_address(found)
                if not any(address in net for net in DOCUMENTATION_RANGES):
                    raise ValueError(f"{self.id}: {found} is routable; use RFC 5737 documentation addresses")
        return self

    def _texts(self) -> list[str]:
        return [s.message for s in self.signals] + [s.entity for s in self.signals] + [
            e.source for e in self.access] + [e.target for e in self.access]

    @property
    def answer(self) -> HypothesisSpec:
        return max(self.hypotheses, key=lambda h: h.confidence)


def entity_ref(key: str) -> EntityRef:
    kind, _, name = key.partition(":")
    if not name:
        raise ValueError(f"entity {key!r} is not kind:name")
    return EntityRef(kind=EntityKind(kind), id=name, name=name)


@dataclass
class Signal:
    """One observation the incident will cite, and the entity it happened to."""

    id: str
    entity: EntityRef
    at_offset_seconds: float
    detection: str
    message: str
    severity: Severity = Severity.WARNING
    confidence: float = 0.9


@dataclass
class Scenario:
    """A written incident, the telemetry it cites, and the paths that telemetry establishes."""

    incident: Incident
    signals: list[Signal] = field(default_factory=list)
    access: list[Edge] = field(default_factory=list)

    def events(self, now: datetime) -> list[Event]:
        """The telemetry, shifted so the newest signal landed `LATEST_SIGNAL_AGO` before now. Intervals
        are kept, because they are the argument: four minutes between two sign-ins rules out travel."""
        newest = max(signal.at_offset_seconds for signal in self.signals)
        shift = newest + LATEST_SIGNAL_AGO.total_seconds()
        return [
            Event(
                id=signal.id,
                event_class=EventClass.SECURITY,
                source="demo",
                occurred_at=now + timedelta(seconds=signal.at_offset_seconds - shift),
                observed_at=now + timedelta(seconds=signal.at_offset_seconds - shift),
                entity_ref=signal.entity,
                severity=signal.severity,
                payload=SecurityPayload(
                    detection_type=signal.detection,
                    principal=signal.entity.id,
                    confidence=signal.confidence,
                ),
                # Says what it is: no view can present a written drill as something observed.
                provenance=Provenance(source_system="demo-scenario", query=self.incident.id),
                labels={"summary": signal.message},
            )
            for signal in self.signals
        ]


def plan(*action_ids: str) -> list[PlanStep]:
    """Plan steps carry the registry's post-state and rollback, never a copy that could drift."""
    return [
        PlanStep(
            order=order,
            action_id=action_id,
            expected_post_state=get_action(action_id).expected_post_state,
            rollback_action_id=get_action(action_id).rollback_action_id,
        )
        for order, action_id in enumerate(action_ids, start=1)
    ]


def build(drill: Drill, now: datetime) -> Scenario:
    signals = [
        Signal(s.id, entity_ref(s.entity), s.at, s.detection, s.message, s.severity, s.confidence)
        for s in drill.signals
    ]
    incident = Incident(
        id=drill.id,
        severity=drill.severity,
        opened_at=now - timedelta(seconds=drill.opened),
        affected_entities=[entity_ref(key) for key in drill.affected],
        impact=Impact(
            estimated_users_affected=drill.impact.users,
            affected_services=list(drill.impact.services),
            blast_radius_entities=drill.impact.blast_radius,
        ),
        hypotheses=[
            Hypothesis(statement=h.statement, confidence=h.confidence, evidence=list(h.evidence),
                       contradicted_by=list(h.contradicted_by), mechanism=list(h.mechanism))
            for h in drill.hypotheses
        ],
        causal_chain=[
            CausalLink(
                entity=entity_ref(link.entity),
                transition=link.transition,
                evidence=list(link.evidence),
                attack_technique=AttackTechnique(**link.technique.model_dump()) if link.technique else None,
            )
            for link in drill.chain
        ],
        plan=plan(*drill.plan),
        simulation_of=drill.simulation_of,
        sources=[Source(**source.model_dump()) for source in drill.sources],
    )
    for step in drill.progress:
        incident.transition_to(step.state, step.actor, step.why)
    access = [Edge(source=e.source, target=e.target, kind=e.kind, evidence=list(e.evidence)) for e in drill.access]
    return Scenario(incident=incident, signals=signals, access=access)


def load(path: Path) -> Drill:
    return Drill.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def load_all(folder: Path = FOLDER) -> list[Drill]:
    return [load(path) for path in sorted(folder.glob("*.yaml"))]
