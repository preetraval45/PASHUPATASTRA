# Which security datasets the training product may use

- **Status:** Proposed. The findings are checked; the decision is the owner's (RP-112).
- **Date:** 2026-11-29
- **Phase:** Block J, J1 Training core

## Context

Block J sells security training, so drills built from real attack logs become part of a commercial
product. For each candidate dataset there are three questions: may the raw logs be served to
learners, may scenarios be derived from them, and is commercial use allowed?

Findings, read from each repository on 29 November 2026 (licence file, README and GitHub's licence
detection):

| Dataset | Licence | Serve raw logs | Derive scenarios | Commercial use | Notes |
|---|---|---|---|---|---|
| [OTRF Security-Datasets](https://github.com/OTRF/Security-Datasets) | **MIT** (LICENSE file, since 2 Aug 2021) | Yes, with the copyright notice | Yes | Yes | The README still has a "License: GPL-3.0" paragraph, linking to a licence file that no longer exists; it predates the move to MIT. Before Aug 2021 the project was GPL-3.0. |
| [EVTX-ATTACK-SAMPLES](https://github.com/sbousseaden/EVTX-ATTACK-SAMPLES) | **GPL-3.0** | Only under GPL-3.0 terms | Uncertain: a scenario that copies event text may be a derivative work | Allowed, but copyleft applies to what is distributed | The strictest of the five. |
| [Splunk BOTS v1](https://github.com/splunk/botsv1) | **CC0 1.0** | Yes | Yes | Yes | Shipped pre-indexed for Splunk; extracting events needs Splunk Enterprise (free trial). |
| [Splunk BOTS v2](https://github.com/splunk/botsv2) | **CC0 1.0** | Yes | Yes | Yes | As v1. |
| [Splunk BOTS v3](https://github.com/splunk/botsv3) | **CC0 1.0** | Yes | Yes | Yes | As v1. |

This is a reading of the licences, not legal advice. The GPL question in particular is one a lawyer
should answer before any GPL-derived content ships in a paid product.

## Decision

*Proposed, for the owner to accept or change:*

1. **OTRF Security-Datasets is the primary source** (RP-114): MIT, built for replaying attacks, and
   mapped to ATT&CK. Each drill derived from it names its OTRF dataset and carries the MIT notice.
   Use only versions published after the 2 Aug 2021 relicensing.
2. **Splunk BOTS v1–v3 are the second source.** CC0 is the least restrictive licence there is; the
   cost is practical (events must be exported from a Splunk install), not legal.
3. **EVTX-ATTACK-SAMPLES is for testing only:** detections and parsers may be checked against it,
   but no drill shipped to a buyer copies its events, until counsel says otherwise.

## Consequences

**Enables:**
- RP-114 can start on OTRF chains as soon as this is accepted.
- Every drill states where its events came from, and under which licence.

**Rules out:**
- Shipping GPL-3.0 event text inside paid scenarios without a legal opinion.

**Revisit when:**
- OTRF corrects its README, or changes its licence again.
- A lawyer reviews the GPL question, or a buyer's procurement asks for a data-provenance statement.

## Alternatives considered

- **Treat OTRF as GPL-3.0, as its README text says.** The LICENSE file governs, and it is MIT;
  following the stale paragraph would discard the best-fitting dataset for no legal reason. The
  inconsistency is recorded here so a reviewer sees it was noticed.
- **Use EVTX-ATTACK-SAMPLES freely, since scenarios are rewritten.** Possibly right, but a
  derivative-work argument is a legal call, and the other four sources make it unnecessary.
