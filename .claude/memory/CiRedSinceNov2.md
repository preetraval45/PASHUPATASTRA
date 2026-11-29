# CI was red from 2 Nov to 29 Nov; nothing deployed

- **Date:** 2026-11-29
- **Phase:** Ops
- **Commit(s):** this push

## What changed

- Core tests: Smriti forgets after 90 days of wall-clock time, and testsmriti/testlearning/testreasoning pinned their fixtures to 17–18 Aug 2026, so recall returned nothing from ~2 Nov (17 failures). Fixtures now anchor to yesterday.
- `ruff check services/api` failed on an `l` variable in feeds/history.py (E741).
- Hidden behind those: three harness tests caught Kushmanda's prose (card, PAPER §7.2, Kaggle notebook and dataset text) quoting numbers from before its 2 Nov retrain. Updated to the measured numbers.
- scripts/: E402 on deliberate sys.path imports marked `noqa`.

## Why

deploy-api and deploy-site need core and api green, so the API in production stayed at its 2 Nov build: no gzip, no web answers, no ranker.

## Decisions made

- **Kushmanda's retrain regressed declining (0.543 → 0.194) and lookup (0.528 → 0.434).** The card and paper now say v3 leads on declining too, so the stated reason to serve v2 no longer holds. Which to serve is the owner's call; not changed.
- Local `openapi --check` and `testexcessiveagency` route test fail only with the newer local Pydantic (Verdict splits into -Input/-Output); CI passes them. Don't regenerate openapi.json locally.

## Open questions

- AWS ops fails on IAM: user `Claude` lacks ses:CreateEmailIdentity and ses:GetAccount. Owner must add them.
- Node 20 action deprecation warnings: dependabot's action-bump PRs fix them once main is green.

## Next session should

- Confirm the CI run for this push is green and that /agent/ask answers "What is the capital of Italy?" from Wikipedia; then run `python scripts/askeval.py --set test2` against production and add the row to docs/research/ask.md.
- Read CI with the unauthenticated API: `curl https://api.github.com/repos/preetraval45/PASHUPATASTRA/actions/runs?per_page=50`, then `/runs/<id>/jobs` and `/check-runs/<job id>/annotations` (60 requests/hour).
