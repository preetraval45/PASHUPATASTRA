# Blue Team drills are YAML (RP-111)

- **Date:** 2026-11-29
- **Phase:** Block J — J1 Training core
- **Commit(s):** this push

## What changed

The five drills live in `packages/core/pashupatastra/drills/*.yaml`; `pashupatastra/drills.py` holds the schema (Drill and its Spec models, `extra="forbid"`), the validator, `build(drill, now) -> Scenario` and `load_all()`. `services/api/app/demoincidents.py` is now a loader that keeps `scenarios()` and `INJECTION_0904`. The YAML ships in the core wheel (checked).

## Why

Block J (owner, 29 Nov) makes training the product; scenario authors (RP-113 generator, RP-114/115 OTRF scenarios, the no-code builder later) need a data format, not Python.

## Decisions made

- Schema in core, next to Kaal, so the RP-113 generator can emit the same `Drill` objects.
- Authoring notes (`about`, edge `why`) carried over from the Python comments; tests assert they never reach a briefing.
- Golden snapshot `packages/core/tests/drills-golden.json` was produced by the Python builders before deletion; transition timestamps are excluded (wall clock).
- Block J was written into the plan by a parallel session and committed here at the owner's word (821e96c).

## Lesson (same day)

A lint-only edit to `packages/sati/sati/sources/smd.py` retrained every model: `sources/**` is the
`shared` filter in train-sati.yml. Retrains move LightGBM numbers by a point, so hand-written cards
went stale (Katyayani's card, fixed). Touch `sources/` only when a retrain is intended.

## Open questions

- Owner decisions marked in Block J: paper first, the pause list, the tighten-never-loosen ADR (RP-134). RP-112 (dataset licences) needs the owner.

## Next session should

- RP-113 done the same day (`pashupatastra.kaal.security`). Decoys carry `fits`: a decoy on an attack it does not imitate teaches nothing.
- RP-115 needs `seed.seed_security` to accept drills other than the five (it loads `demoincidents.scenarios()` only), and negatives (no chain) are not playable until `game.opening_alert` stops reading only chain evidence.
- RP-112 (licences) and the three Block J decisions wait on the owner.
