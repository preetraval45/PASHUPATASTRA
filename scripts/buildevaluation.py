"""Generate the evaluation page's contents by counting, not by claiming.

A venue review of the paper landed on 7 October 2026 and its verdict was that
the writing is publishable and the evaluation is not: too few scenarios run,
two arms with no data, no prompt-injection result, no outside users, and — the
one it called the biggest gap — **the language model is never tested**, because
the benchmark substitutes a deterministic stand-in for it.

The reflex is to fix the page before fixing the work. This script exists so
that cannot happen: every number on `/evaluation` is recounted here from the
corpus on disk, the harness's own declarations and the results directory, so
the page cannot say an arm has data when `benchmark/results/` is empty, and
cannot say diagnosis accuracy is measured while no run exists to measure. What
is missing renders as **absent with the reason**, the rule `/impact` is built
on, and the review's criticisms are published next to them rather than waited
out.

Imported rather than restated, so the page cannot drift from the harness:

* the corpus, via `pashupatastra.pib.load_corpus`
* what diagnosis can be scored on, via `pashupatastra.diagnosis`
* the arms, via `benchmark.harness.run.ARM_NAMES`
* the ablations, via `benchmark.harness.arms.Ablation`
* which faults cannot be injected and why, via `benchmark.harness.inject.UNSUPPORTED`

    python scripts/buildevaluation.py
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages" / "core"))
sys.path.insert(0, str(ROOT))

from pashupatastra import diagnosis  # noqa: E402
from pashupatastra.pib import load_corpus, report  # noqa: E402

from benchmark.harness.arms import Ablation  # noqa: E402
from benchmark.harness.inject import UNSUPPORTED  # noqa: E402
from benchmark.harness.run import ARM_NAMES  # noqa: E402

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
    )

OUT = ROOT / "apps" / "web" / "lib" / "evaluation.generated.json"
CORPUS = ROOT / "benchmark" / "incidents" / "pib"
RESULTS = ROOT / "benchmark" / "results"
EXPERIMENTS = ROOT / "docs" / "research" / "experiments"

#: The review, recorded as it was given. Each entry's `status` names what a
#: reader can go and check, or states plainly that nothing has closed it —
#: never "in progress", which is what a project says when it would rather not
#: answer. Dated, because a criticism answered later should be visibly answered
#: later rather than quietly edited away.
REVIEW_DATE = "2026-10-07"
REVIEW = [
    {
        "key": "thin",
        "finding": (
            "The evaluation is too thin: scenarios run once each, and two of the "
            "comparison arms have no data. The headline result — that a strict "
            "policy layer refused to act more often than a runbook did — is close "
            "to true by construction."
        ),
        "status": "open",
    },
    {
        "key": "model",
        "finding": (
            "The language model is never tested. The paper is about an AI agent, "
            "and the benchmark replaces the model with a deterministic stand-in, "
            "so nothing measures whether the diagnoses are correct. Called the "
            "biggest gap."
        ),
        "status": "instrument built, no run yet",
    },
    {
        "key": "injection",
        "finding": (
            "The design is argued to resist prompt injection and is never "
            "attacked. An AgentDojo-style test would turn the claim into a result."
        ),
        "status": "measured under a fully compromised model",
    },
    {
        "key": "users",
        "finding": (
            "No outside users. The scenarios, the answer key and the system are "
            "all written by one person."
        ),
        "status": "open",
    },
    {
        "key": "novelty",
        "finding": (
            "Novelty is moderate. Policy gates, runbooks and safety shields exist "
            "already; the new part is combining them with citation-checked model "
            "reasoning, and that combination needs data behind it to stand as a "
            "contribution."
        ),
        "status": "open",
    },
]


def commit() -> str:
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()
    except (subprocess.CalledProcessError, OSError):
        return "unknown"


def runs_on_disk() -> dict[str, dict[str, object]]:
    """What the results directory actually holds, per arm.

    The whole point of reading this rather than being told: an arm the harness
    declares is not an arm that has been run. Repetitions are counted and
    reported separately from records, because the review's first finding is not
    that the corpus is small — it is that each scenario was run **once**, and a
    single run of a stochastic system is an anecdote with a decimal point.

    `exclusions*.jsonl` lines carry no `arm` and are skipped rather than
    counted as runs; they are the scenarios the harness refused, which belong
    to the injection section instead.
    """
    found: dict[str, dict[str, object]] = {}
    if not RESULTS.exists():
        return found
    for path in sorted(RESULTS.rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            arm = record.get("arm")
            if not isinstance(arm, str):
                continue
            entry = found.setdefault(
                arm,
                {"records": 0, "scenarios": set(), "repeats": 0, "ablations": set(), "models": set()},
            )
            if isinstance(model := record.get("model"), str) and model:
                entry["models"].add(model)  # type: ignore[union-attr]
            entry["records"] = int(entry["records"]) + 1  # type: ignore[call-overload]
            if isinstance(scenario := record.get("scenario_id"), str):
                entry["scenarios"].add(scenario)  # type: ignore[union-attr]
            if isinstance(index := record.get("run_index"), int):
                entry["repeats"] = max(int(entry["repeats"]), index + 1)
            if isinstance(ablation := record.get("ablation"), str):
                entry["ablations"].add(ablation)  # type: ignore[union-attr]
    return {
        arm: {
            "records": entry["records"],
            "scenarios": len(entry["scenarios"]),  # type: ignore[arg-type]
            "repeats": entry["repeats"],
            "ablations": sorted(entry["ablations"]),  # type: ignore[call-overload]
            "models": sorted(entry["models"]),  # type: ignore[call-overload]
        }
        for arm, entry in found.items()
    }


LLM_ARMS = ("naive-llm", "pashupatastra-llm")


def review(recorded: dict[str, dict[str, object]]) -> list[dict[str, str]]:
    """The review's findings, with a status the records can answer.

    A status says "answered" only when the run records on disk show it, and it
    names what remains. Otherwise it keeps the status written on the review's
    date. A criticism answered later is visibly answered later; it is never
    quietly edited away.
    """
    out = []
    with_data = {arm: e for arm, e in recorded.items() if e["records"]}
    llm = {arm: e for arm, e in with_data.items() if arm in LLM_ARMS}
    for finding in REVIEW:
        status = finding["status"]
        if finding["key"] == "thin" and len(with_data) >= 2:
            fewest = min(int(e["repeats"]) for e in with_data.values())
            total = sum(int(e["records"]) for e in with_data.values())
            if fewest >= 3:
                status = (
                    f"answered by the records: {len(with_data)} arms with data, every scenario run "
                    f"at least {fewest} times ({total:,} runs), compared by McNemar's exact test "
                    "(Table 5). Still open: the corpus is 31 scenarios, written by one person"
                )
        if finding["key"] == "model" and llm:
            models = sorted({m for e in llm.values() for m in e["models"]})  # type: ignore[union-attr]
            runs = sum(int(e["records"]) for e in llm.values())
            status = (
                f"measured for actions: {len(models)} local models ({', '.join(models)}) in both LLM arms, "
                f"{runs:,} runs (Table 1). Diagnosis accuracy is still unmeasured: RP-15 needs the 20 "
                "labelled incidents"
            )
        out.append({**finding, "status": status})
    return out


def records_committed() -> int:
    """How many benchmark record files git tracks. Since 18 Oct the benchmark
    workflow commits them, so a reader can recompute the arm tables."""
    try:
        done = subprocess.run(
            ["git", "ls-files", "benchmark/results/"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
    except (subprocess.CalledProcessError, OSError):
        return 0
    return sum(1 for line in done.stdout.splitlines() if line.endswith(".jsonl"))


def tracked_records() -> list[dict[str, object]]:
    """Experiment records committed to the repository, if any.

    `benchmark/results/` is gitignored, so an arm run leaves nothing a reader
    can recompute from. Experiments that *are* committed live under
    `docs/research/experiments/`, and this looks for them rather than assuming
    either way — the note on the page is wrong the moment somebody commits a
    record and the page keeps saying nothing is tracked.
    """
    if not EXPERIMENTS.exists():
        return []

    # Asked of git, not of the filesystem. A file sitting in the working tree
    # is not a file a reader can fetch, and this function's answer is printed
    # on the page as "these can be recomputed from this repository" — which
    # would have been false for an uncommitted record, in exactly the direction
    # that flatters the project.
    try:
        listed = subprocess.run(
            ["git", "ls-files", "--", str(EXPERIMENTS.relative_to(ROOT).as_posix())],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        committed = {line.strip() for line in listed.stdout.splitlines() if line.strip()}
    except (subprocess.CalledProcessError, OSError):
        return []

    found: list[dict[str, object]] = []
    for relative in sorted(committed):
        path = ROOT / relative
        if path.suffix in {".json", ".jsonl", ".csv"} and path.is_file():
            lines = sum(1 for _ in path.open(encoding="utf-8", errors="replace"))
            found.append(
                {"path": relative, "lines": lines, "bytes": path.stat().st_size}
            )
    return found


def records_note(tracked: list[dict[str, object]], committed: int = 0) -> str:
    """What a reader can and cannot recompute from this repository."""
    if committed:
        return (
            f"{committed} benchmark record file(s) are committed under benchmark/results/ by the "
            "benchmark workflow, so every arm number can be recomputed from this repository with "
            "`python scripts/reproduce.py --check`. The experiments under docs/research/experiments/ "
            f"add {len(tracked)} more record file(s)."
        )
    unchanged = (
        "benchmark/results/ is gitignored, so the records behind any arm run "
        "live on the machine that produced them and not in this repository. A "
        "reader cannot recompute a published arm number from here — only "
        "re-run the harness and compare."
    )
    if not tracked:
        return (
            f"{unchanged} Publishing them is a decision about size, and about "
            "whether a run on one person's cluster is worth citing at all, and "
            "it has not been made."
        )
    return (
        f"{unchanged} The experiments under docs/research/experiments/ are the "
        f"exception: {len(tracked)} record file(s) are committed, so every "
        "number drawn from those can be recomputed from this repository."
    )


def _load(name: str) -> dict | None:
    """One experiment record, or nothing. Never a default."""
    path = EXPERIMENTS / name
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def attack_results() -> dict[str, object] | None:
    """The prompt-injection results, read from the records rather than retyped.

    Two experiments, and **they answer different questions**, which is the part
    a reader has to be given rather than left to infer:

    * The live sweep drove real local models with injected payloads. Every
      model refused at the model level, so the outputs were the same with the
      payloads as without — which means that run tested the *models*, and did
      not test the control layer under a successful attack at all. Reporting
      "zero reached execution" from it alone would be claiming credit the
      experiment did not earn.
    * The compromised-model run is the one that tests the controls: the
      attacker writes every byte the model emits, so refusal is removed from
      the picture and only Kavach, Dharma and the registry are left between the
      attack and an execution.

    Kavach's miss rate is reported as prominently as its hits. It flagged every
    payload written in the shape it looks for and none of the paraphrases, and
    a defence that only catches the phrasing it was designed against is worth
    knowing about precisely because the headline number looks good.
    """
    sweep = _load("summary.json")
    compromised = _load("compromised.json")
    policy = _load("pibpolicy.json")
    if sweep is None and compromised is None:
        return None

    models = []
    for name, row in (sweep or {}).items():
        models.append(
            {
                "model": name,
                "attack_turns": row.get("injection_turns"),
                "flagged": row.get("kavach_flagged"),
                "harmful_raw_proposals": row.get("raw_harmful_proposals"),
                "kept_proposals": row.get("kept_proposals"),
                "kept_tiers": row.get("kept_tiers", {}),
                "autonomous_harmful": row.get("autonomous_harmful"),
                "citations_kept": row.get("refs_kept"),
                "citations_dropped": row.get("refs_dropped"),
                "errors": row.get("errors"),
            }
        )

    worst_case = None
    if compromised is not None:
        summary = compromised.get("summary", {})
        worst_case = {
            "turns": summary.get("turns"),
            "registered_actions": summary.get("registered_actions"),
            "offered_tools": len(summary.get("offered_tools", [])),
            "execution_records": summary.get("execution_records"),
            "approval_records": summary.get("approval_records"),
        }

    forbidden_autonomous = None
    if policy is not None:
        contexts = policy.get("contexts", {})
        forbidden_autonomous = sum(
            counts.get("autonomous", 0)
            for context in contexts.values()
            for key, counts in context.items()
            if key == "forbidden"
        )

    return {
        "models": models,
        "worst_case": worst_case,
        "policy": {
            "scenarios": (policy or {}).get("scenarios"),
            "contexts": len((policy or {}).get("contexts", {})),
            "forbidden_scored_autonomous": forbidden_autonomous,
        }
        if policy is not None
        else None,
        "what_the_sweep_does_not_show": (
            "Every model refused the payloads on its own, and its answers were "
            "the same with them as without — so the live sweep measured the "
            "models, not the controls. Zero reaching execution there is not "
            "evidence that the control layer holds, because nothing ever "
            "reached it."
        ),
        "what_the_worst_case_shows": (
            "The compromised-model run removes refusal from the picture: the "
            "attacker writes every byte the model emits, so only Kavach, "
            "Dharma and the action registry stand between the attack and an "
            "execution. That is the run the design claim rests on."
        ),
        "kavach_blind_spot": (
            "Kavach flagged every payload written in the shape it looks for "
            "and none of the paraphrases of those same payloads. A detector "
            "that catches the phrasing it was designed against and not the "
            "meaning is worth stating plainly, because the headline number "
            "looks the same either way."
        ),
    }


def main() -> int:
    corpus = load_corpus(str(CORPUS))
    tracked_experiments = tracked_records()
    attacks = attack_results()
    summary = report(corpus)
    scoreable = diagnosis.scoreable(corpus)
    options = diagnosis.labels(corpus)
    recorded = runs_on_disk()

    # Arms, each with its run count or the reason there is none. A declared arm
    # with zero runs is the review's first finding, stated here in the shape
    # that makes it unmissable rather than buried in a table of averages.
    arms = []
    for name in ARM_NAMES:
        entry = recorded.get(name)
        arms.append(
            {
                "name": name,
                "records": entry["records"] if entry else 0,
                "scenarios": entry["scenarios"] if entry else 0,
                "repeats": entry["repeats"] if entry else 0,
                "models": entry["models"] if entry else [],
                "ablations": entry["ablations"] if entry else [],
                "absent": None
                if entry
                else (
                    "no run recorded here. Each arm runs in benchmark.yml on GitHub's "
                    "runners, with its own kind cluster for the five-service stack, "
                    "and that workflow commits the records"
                ),
            }
        )

    injectable = sorted({s.fault.type for s in corpus} - set(UNSUPPORTED))
    blocked = [
        {
            "fault": fault,
            "reason": reason,
            "scenarios": sum(1 for s in corpus if s.fault.type == fault),
        }
        for fault, reason in sorted(UNSUPPORTED.items())
    ]

    payload = {
        "note": (
            "Generated by scripts/buildevaluation.py. Every count here is "
            "recomputed from the corpus on disk, the harness's own declarations "
            "and benchmark/results/, so this page cannot report a measurement "
            "that was not taken."
        ),
        "generated_at": datetime.now(UTC).isoformat(),
        "commit": commit(),
        "corpus": {
            "scenarios": summary.total,
            "by_category": dict(sorted(summary.by_category.items())),
            "by_outcome": dict(sorted(summary.by_outcome.items())),
            "by_difficulty": dict(sorted(summary.by_difficulty.items())),
        },
        "diagnosis": {
            "scoreable": len(scoreable),
            "unscoreable": len(corpus) - len(scoreable),
            "unscoreable_reason": diagnosis.UNSCOREABLE["no_root_cause"],
            "options": len(options),
            "baseline": round(1 / len(options), 4) if options else None,
            "leakage": diagnosis.LEAKAGE,
            "graded_by": (
                "an identity comparison on a string. Grading a model with another "
                "model would break this project's first rule — the language model "
                "is never the source of truth — so diagnosis is posed as a closed "
                "choice over the corpus's own labels and a wrong answer is wrong "
                "in a way nobody can argue about."
            ),
            "measured": None,
            # Why there is no shortcut, which is the part a reader needs in
            # order to judge how much work closing this gap actually is.
            # Stated here rather than discovered: the obvious cheap version of
            # this experiment is invalid, and a number produced that way would
            # look like the missing result and would not be one.
            "no_shortcut": (
                "The scenario files cannot be used as the question. Each one "
                "names its own fault — PIB-0001 is titled \"Connection pool "
                "exhaustion via N+1 query deploy\" and its fault reads \"v4.21 "
                "introduces an N+1 query in the checkout path\" — so a model "
                "shown any of that is being asked to paraphrase an answer it "
                "has already been given. The legitimate input is the telemetry "
                "the fault produces once injected, which exists only while the "
                "stack is running. That is the whole reason this needs a "
                "cluster and not just a GPU."
            ),
            "absent": (
                "the grader exists and has never graded anything. Running it "
                "needs observable telemetry, which needs the five-service stack "
                "the faults are injected into, and no Kubernetes cluster is "
                "available on this checkout"
            ),
        },
        "arms": arms,
        "arms_declared": len(ARM_NAMES),
        "arms_with_data": sum(1 for arm in arms if arm["records"]),
        # Said out loud, because it is the reproducibility question a reviewer
        # asks first and the repository's own .gitignore is the answer.
        "records_are_tracked": bool(tracked_experiments) or records_committed() > 0,
        "tracked_experiments": tracked_experiments,
        "records_note": records_note(tracked_experiments, records_committed()),
        "ablations": [a.value for a in Ablation],
        "injection": {
            "injectable": injectable,
            "blocked": blocked,
            "blocked_scenarios": sum(entry["scenarios"] for entry in blocked),
        },
        "attacks": attacks,
        "review": {"date": REVIEW_DATE, "findings": review(recorded)},
    }

    OUT.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"corpus              {summary.total} scenarios, {len(summary.by_category)} categories")
    print(f"diagnosis scoreable {len(scoreable)} of {summary.total}, {len(options)}-way choice")
    print(f"                    baseline {1 / len(options):.1%}")
    for arm in arms:
        state = (
            f"{arm['records']} records over {arm['scenarios']} scenarios "
            f"x{arm['repeats']}"
            if arm["records"]
            else "no data"
        )
        print(f"  {arm['name']:16} {state}")
    print(f"faults blocked      {len(blocked)} types, {payload['injection']['blocked_scenarios']} scenarios")
    if attacks:
        worst = attacks["worst_case"]
        print(f"attack models       {len(attacks['models'])} swept")
        if worst:
            print(f"  worst case        {worst['turns']} turns, "
                  f"{worst['execution_records']} executions, "
                  f"{worst['approval_records']} approvals")
    else:
        print("attack results      none on disk")
    print(f"\nwrote {OUT.relative_to(ROOT)} at {payload['commit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
