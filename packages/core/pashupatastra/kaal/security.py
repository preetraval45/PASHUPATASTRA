"""Kaal's security generator (RP-113): Blue Team drills written by seed, in the RP-111 drill format.

Every drill is an organisation (accounts, workstations, servers, outside addresses), an attack chain
assembled from ATT&CK steps, the benign explanation an analyst would weigh against it, and the
evidence that rules that explanation out. About 40% also carry a decoy: a benign look-alike event
(a scheduled PowerShell job, a pen-test account) that the right answer never cites. About 20% are
negatives: nothing malicious happened, the benign reading is the answer, and there is no chain.

Each drill is returned as a validated `drills.Drill`, so every check RP-111 makes applies here too,
with a `Label` that says what was generated. The same seed writes the same drills.

    python -m pashupatastra.kaal.security --n 200 --seed 1 --out build/drills
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from pathlib import Path

import yaml

from ..drills import Drill

DECOY_SHARE = 0.4
NEGATIVE_SHARE = 0.2

FIRST = ["a", "b", "c", "d", "e", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "v", "y", "z"]
LAST = ["rivera", "okafor", "chen", "patel", "kowalski", "nguyen", "haddad", "silva", "moreau", "tanaka",
        "osei", "lindqvist", "farouk", "mehta", "duarte", "novak", "kim", "adeyemi", "brennan", "sato"]
SERVERS = ["fs-01", "fs-02", "app-03", "app-07", "db-02", "web-01", "dc-01", "erp-01"]
OUTSIDE = [f"203.0.113.{n}" for n in range(10, 250, 7)] + [f"198.51.100.{n}" for n in range(10, 250, 9)]


@dataclass(frozen=True)
class Step:
    technique: tuple[str, str, str]
    """(id, name, tactic) as ATT&CK lists them."""
    entity: str
    detection: str
    message: str
    gap: tuple[int, int]
    """Seconds after the previous step, drawn between these bounds."""
    severity: str = "warning"


@dataclass(frozen=True)
class Attack:
    name: str
    severity: str
    difficulty: str
    steps: tuple[Step, ...]
    answer: str
    mechanism: tuple[str, ...]
    rival: str
    rival_cites: int
    """Index of the step the benign reading leans on."""
    ruled_out_by: tuple[int, ...]
    """Indices of the steps that contradict the benign reading."""
    plan: tuple[str, ...]


@dataclass(frozen=True)
class Benign:
    name: str
    signals: tuple[Step, ...]
    answer: str
    alarm: str
    """The malicious reading a nervous analyst would reach for."""
    alarm_cites: int
    ruled_out_by: tuple[int, ...]


@dataclass(frozen=True)
class Decoy:
    name: str
    fits: tuple[str, ...]
    """The attacks it is a plausible look-alike for; on any other it would teach nothing."""
    entity: str
    detection: str
    message: str
    reading: str
    """The wrong conclusion the look-alike invites."""


@dataclass(frozen=True)
class Label:
    id: str
    template: str
    negative: bool
    decoy: str | None
    tactics: tuple[str, ...]
    techniques: tuple[str, ...]
    difficulty: str


ATTACKS = (
    Attack(
        "password-spray", "critical", "easy",
        (
            Step(("T1110.003", "Password Spraying", "Credential Access"), "flow:{ext}->sso-portal:443",
                 "auth_failure_burst", "{n_fail} failed sign-ins across {n_users} accounts from {ext} in {mins} minutes",
                 (0, 0)),
            Step(("T1078.004", "Cloud Accounts", "Defense Evasion"), "account:{user}", "auth_success_after_failures",
                 "successful sign-in for {user} from {ext}, after the failures", (120, 600), "critical"),
            Step(("T1078", "Valid Accounts", "Persistence"), "asset:sso-portal", "session_issued",
                 "new session issued to {user} on a device never seen for this account", (30, 240)),
        ),
        "A password spray against the SSO portal succeeded on {user}: many accounts tried from {ext}, then one success.",
        ("one password tried against many accounts", "{user}'s password among them", "a session issued to a new device"),
        "{user} mistyped a password a few times, then signed in.", 1, (0, 2),
        ("revoke_session", "require_mfa_reauth"),
    ),
    Attack(
        "macro-to-beacon", "critical", "medium",
        (
            Step(("T1566.001", "Spearphishing Attachment", "Initial Access"), "asset:{user}-mailbox", "attachment_delivered",
                 "message from an outside sender delivered to {user} with invoice_{num}.docm attached", (0, 0)),
            Step(("T1204.002", "Malicious File", "Execution"), "process:{ws}/winword", "office_child_process",
                 "WINWORD.EXE on {ws} started powershell.exe with an encoded command", (60, 900), "critical"),
            Step(("T1059.001", "PowerShell", "Execution"), "process:{ws}/powershell", "script_download",
                 "powershell.exe on {ws} downloaded and ran a script from {ext}", (5, 60)),
            Step(("T1071.001", "Web Protocols", "Command and Control"), "flow:{ws}->{ext}:443", "beaconing",
                 "{ws} connects to {ext}:443 every {beat} seconds, first contact today", (120, 600)),
        ),
        "A macro in a mailed document ran PowerShell on {ws}, which now beacons to {ext}.",
        ("a .docm delivered to {user}", "Word starts PowerShell", "a script fetched from outside", "a regular callback"),
        "IT's scheduled PowerShell maintenance ran on {ws}.", 2, (1, 3),
        ("isolate_host", "quarantine_email", "block_ip"),
    ),
    Attack(
        "rdp-brute-persistence", "high", "medium",
        (
            Step(("T1110.001", "Password Guessing", "Credential Access"), "flow:{ext}->{srv}:3389", "rdp_failure_burst",
                 "{n_fail} failed RDP logons to {srv} from {ext}", (0, 0)),
            Step(("T1078", "Valid Accounts", "Initial Access"), "account:{user}", "rdp_success_after_failures",
                 "RDP logon to {srv} as {user} from {ext} succeeded", (60, 900), "critical"),
            Step(("T1136.001", "Local Account", "Persistence"), "host:{srv}", "local_account_created",
                 "local account svc_{num} created on {srv} and added to Administrators", (60, 600)),
            Step(("T1562.001", "Disable or Modify Tools", "Defense Evasion"), "host:{srv}", "edr_tamper",
                 "endpoint protection service on {srv} stopped by svc_{num}", (30, 300), "critical"),
        ),
        "RDP on {srv} was guessed from {ext}; the intruder added an admin account and stopped endpoint protection.",
        ("password guessing over RDP", "a guess succeeds", "a new local admin", "protection switched off"),
        "{user} did routine administration on {srv}.", 1, (0, 2, 3),
        ("isolate_host", "disable_account", "block_ip"),
    ),
    Attack(
        "archive-and-exfiltrate", "high", "hard",
        (
            Step(("T1078", "Valid Accounts", "Initial Access"), "account:{user}", "unusual_logon_time",
                 "{user} signed in to {srv} at {hour}:{minute:02d}, outside their usual hours", (0, 0)),
            Step(("T1560.001", "Archive via Utility", "Collection"), "process:{srv}/7z", "bulk_archive",
                 "7z.exe on {srv} packed {gb} GB of the finance share into one archive", (300, 1800)),
            Step(("T1567.002", "Exfiltration to Cloud Storage", "Exfiltration"), "flow:{srv}->{ext}:443", "large_upload",
                 "{gb} GB uploaded from {srv} to {ext}, a storage endpoint not in the backup inventory", (120, 900),
                 "critical"),
        ),
        "{user}'s account was used to pack the finance share on {srv} and upload it to {ext}.",
        ("an off-hours sign-in", "the share archived", "the archive sent to unapproved storage"),
        "The nightly backup ran on {srv}.", 2, (0, 2),
        ("isolate_host", "revoke_session", "block_ip"),
    ),
    Attack(
        "ransomware-staging", "critical", "hard",
        (
            Step(("T1021.002", "SMB/Windows Admin Shares", "Lateral Movement"), "flow:{ws}->{srv}:445",
                 "admin_share_write", "{ws} wrote an executable to \\\\{srv}\\ADMIN$, a host it has never written to",
                 (0, 0)),
            Step(("T1490", "Inhibit System Recovery", "Impact"), "process:{srv}/vssadmin", "shadow_copy_delete",
                 "vssadmin.exe delete shadows /all /quiet ran on {srv}", (60, 600), "critical"),
            Step(("T1486", "Data Encrypted for Impact", "Impact"), "host:{srv}", "mass_file_rename",
                 "{n_files} files on {srv} renamed to .locked in {mins} minutes", (30, 300), "critical"),
        ),
        "Ransomware spread from {ws} to {srv}, deleted its shadow copies and is encrypting its files.",
        ("an executable pushed over an admin share", "recovery points deleted", "files renamed as they are encrypted"),
        "Storage maintenance is rotating old files on {srv}.", 2, (1, 2),
        ("isolate_host", "disable_account", "rotate_credentials"),
    ),
    Attack(
        "consent-phishing", "high", "medium",
        (
            Step(("T1566.002", "Spearphishing Link", "Initial Access"), "asset:{user}-mailbox", "link_clicked",
                 "{user} opened a link to a sign-in page for app 'Doc-Sync-{num}'", (0, 0)),
            Step(("T1528", "Steal Application Access Token", "Credential Access"), "asset:oauth-Doc-Sync-{num}",
                 "oauth_consent_new_app", "{user} granted mailbox read to Doc-Sync-{num}, an app never seen in the tenant",
                 (30, 300), "critical"),
            Step(("T1114.002", "Remote Email Collection", "Collection"), "asset:{user}-mailbox", "bulk_mail_read",
                 "Doc-Sync-{num} read {n_mail} messages from {user}'s mailbox in {mins} minutes", (60, 900)),
        ),
        "A consent-phishing app stole a token from {user} and is reading their mailbox.",
        ("a link to a fake sign-in", "consent granted to a new app", "the app reads the mailbox in bulk"),
        "{user} installed a legitimate productivity app.", 1, (1, 2),
        ("revoke_session", "quarantine_email"),
    ),
)

BENIGN = (
    Benign(
        "travelling-user",
        (
            Step(("", "", ""), "account:{user}", "vpn_connect", "{user} connected to the corporate VPN from a hotel network",
                 (0, 0)),
            Step(("", "", ""), "account:{user}", "new_country_signin", "sign-in for {user} from a country not seen for them",
                 (60, 600), "critical"),
            Step(("", "", ""), "account:{user}", "mfa_approved", "{user} approved the MFA prompt on their enrolled phone",
                 (5, 60)),
        ),
        "{user} is travelling: the new-country sign-in came over the VPN and passed MFA on their own phone.",
        "{user}'s account was taken over from abroad.", 1, (0, 2),
    ),
    Benign(
        "approved-pentest",
        (
            Step(("", "", ""), "account:pt-redteam", "port_scan", "pt-redteam scanned {srv} from the testing subnet",
                 (0, 0), "critical"),
            Step(("", "", ""), "asset:change-calendar", "change_window_open",
                 "change CHG-{num} 'external penetration test' is open and names pt-redteam", (-600, -60)),
            Step(("", "", ""), "account:pt-redteam", "scope_respected", "pt-redteam touched only hosts listed in CHG-{num}",
                 (60, 900)),
        ),
        "An approved penetration test: pt-redteam is named in an open change and stayed in scope.",
        "An attacker is scanning {srv}.", 0, (1, 2),
    ),
    Benign(
        "nightly-backup",
        (
            Step(("", "", ""), "flow:{srv}->{ext}:443", "large_upload", "{gb} GB uploaded from {srv} to {ext} at 02:10",
                 (0, 0), "critical"),
            Step(("", "", ""), "asset:backup-inventory", "destination_listed",
                 "{ext} is the approved backup endpoint in the inventory", (-60, -5)),
            Step(("", "", ""), "process:{srv}/backup-agent", "scheduled_job", "the backup agent's scheduled 02:00 job started",
                 (-600, -60)),
        ),
        "The nightly backup: the upload went to the inventory's approved endpoint from the scheduled job.",
        "Data is being exfiltrated from {srv}.", 0, (1, 2),
    ),
)

DECOYS = (
    Decoy("scheduled-powershell", ("macro-to-beacon",), "process:{ws}/powershell-svc", "scheduled_script",
          "scheduled PowerShell job 'nightly-inventory' ran as svc-inventory on {ws}",
          "The PowerShell on {ws} is IT's scheduled inventory job, not an attack."),
    Decoy("pentest-account", ("password-spray", "rdp-brute-persistence"), "account:pt-redteam", "auth_failure_burst",
          "pt-redteam's authorised test under change CHG-{num} produced failed sign-ins this week",
          "The failed sign-ins are the authorised penetration test."),
    Decoy("admin-jump-rdp", ("rdp-brute-persistence", "ransomware-staging"), "account:it.admin", "rdp_logon",
          "it.admin opened RDP to {srv} from the jump host during the change window",
          "An administrator is working on {srv}, and the changes there are planned."),
    Decoy("approved-upload", ("archive-and-exfiltrate",), "flow:{srv}->backup.example.net:443", "large_upload",
          "backup agent uploaded the nightly snapshot of {srv} to the approved endpoint",
          "The upload from {srv} is the routine backup."),
    Decoy("approved-app-consent", ("consent-phishing",), "asset:oauth-Zoom", "oauth_consent",
          "{user} granted calendar access to Zoom, an app on the approved list",
          "{user} only consented to approved apps."),
)


def _org(rng: random.Random) -> dict[str, object]:
    first, last = rng.choice(FIRST), rng.choice(LAST)
    return {
        "user": f"{first}.{last}", "ws": f"ws-{rng.randint(100, 999):04d}", "srv": rng.choice(SERVERS),
        "ext": rng.choice(OUTSIDE), "num": rng.randint(1000, 9999), "n_fail": rng.randint(150, 900),
        "n_users": rng.randint(40, 300), "mins": rng.randint(3, 15), "beat": rng.choice([30, 60, 120, 300]),
        "gb": rng.randint(4, 60), "hour": rng.choice([1, 2, 3, 4, 23]), "minute": rng.randint(0, 59),
        "n_files": rng.randint(2000, 90000), "n_mail": rng.randint(300, 6000),
    }


def _key(template: str, org: dict) -> str:
    kind, _, rest = template.format(**org).partition(":")
    return f"{'network_flow' if kind == 'flow' else kind}:{rest}"


def _times(rng: random.Random, steps) -> list[int]:
    at, out = 0, []
    for i, step in enumerate(steps):
        low, high = step.gap
        if i and low >= 0:
            at += rng.randint(low, high)
        out.append(at if low >= 0 or not i else rng.randint(low, high))
    return out


def _attack(rng: random.Random, index: int, seed: int, org: dict, with_decoy: bool) -> tuple[dict, Label]:
    attack = rng.choice(ATTACKS)
    decoy = rng.choice([d for d in DECOYS if attack.name in d.fits]) if with_decoy else None
    did = f"GEN-{seed}-{index:04d}"
    ids = [f"{did}-{k}" for k in range(len(attack.steps))]
    times = _times(rng, attack.steps)
    signals = [{"id": sid, "entity": _key(step.entity, org), "at": float(t), "detection": step.detection,
                "message": step.message.format(**org), "severity": step.severity}
               for sid, step, t in zip(ids, attack.steps, times, strict=True)]
    hypotheses = [
        {"statement": attack.answer.format(**org), "confidence": round(rng.uniform(0.85, 0.96), 2), "evidence": ids,
         "mechanism": [m.format(**org) for m in attack.mechanism]},
        {"statement": attack.rival.format(**org), "confidence": round(rng.uniform(0.03, 0.09), 2),
         "evidence": [ids[attack.rival_cites]], "contradicted_by": [ids[i] for i in attack.ruled_out_by]},
    ]
    if decoy is not None:
        decoy_id = f"{did}-d"
        signals.append({"id": decoy_id, "entity": _key(decoy.entity, org), "at": float(rng.randint(min(times), max(times))),
                        "detection": decoy.detection, "message": decoy.message.format(**org)})
        hypotheses.append({"statement": decoy.reading.format(**org), "confidence": 0.02, "evidence": [decoy_id],
                           "contradicted_by": [ids[attack.ruled_out_by[0]]]})
    chain = [{"entity": _key(step.entity, org), "transition": step.message.format(**org), "evidence": [sid],
              "technique": dict(zip(("id", "name", "tactic"), step.technique, strict=True))}
             for sid, step in zip(ids, attack.steps, strict=True)]
    keys = list(dict.fromkeys(s["entity"] for s in signals[: len(ids)]))
    drill = {
        "id": did, "title": f"Generated: {attack.name}", "severity": attack.severity,
        "opened": float(rng.randint(600, 3600)), "affected": keys,
        "impact": {"users": 1, "services": [k.split(":", 1)[1] for k in keys if k.startswith("asset:")],
                   "blast_radius": len(keys)},
        "signals": signals, "hypotheses": hypotheses, "chain": chain, "plan": list(attack.plan),
        "progress": [
            {"state": "correlated", "actor": "agent:sentinel", "why": f"{len(ids)} related signals"},
            {"state": "diagnosed", "actor": "agent:analyst", "why": "the benign reading is contradicted by the evidence"},
            {"state": "awaiting_approval", "actor": "dharma", "why": f"{attack.plan[0]} needs approval"},
        ],
    }
    label = Label(did, attack.name, False, decoy.name if decoy else None,
                  tuple(dict.fromkeys(s.technique[2] for s in attack.steps)), tuple(s.technique[0] for s in attack.steps),
                  attack.difficulty)
    return drill, label


def _negative(rng: random.Random, index: int, seed: int, org: dict) -> tuple[dict, Label]:
    benign = rng.choice(BENIGN)
    did = f"GEN-{seed}-{index:04d}"
    ids = [f"{did}-{k}" for k in range(len(benign.signals))]
    times = _times(rng, benign.signals)
    signals = [{"id": sid, "entity": _key(step.entity, org), "at": float(t), "detection": step.detection,
                "message": step.message.format(**org), "severity": step.severity}
               for sid, step, t in zip(ids, benign.signals, times, strict=True)]
    keys = list(dict.fromkeys(s["entity"] for s in signals))
    drill = {
        "id": did, "title": f"Generated: {benign.name}", "severity": "low",
        "opened": float(rng.randint(600, 3600)), "affected": keys,
        "impact": {"users": 0, "services": [], "blast_radius": 0}, "signals": signals,
        "hypotheses": [
            {"statement": benign.answer.format(**org), "confidence": round(rng.uniform(0.85, 0.96), 2), "evidence": ids},
            {"statement": benign.alarm.format(**org), "confidence": round(rng.uniform(0.03, 0.09), 2),
             "evidence": [ids[benign.alarm_cites]], "contradicted_by": [ids[i] for i in benign.ruled_out_by]},
        ],
        "chain": [], "plan": [],
        "progress": [
            {"state": "correlated", "actor": "agent:sentinel", "why": f"{len(ids)} related signals"},
            {"state": "resolved", "actor": "agent:analyst", "why": "benign: the evidence explains the alert"},
        ],
    }
    return drill, Label(did, benign.name, True, None, (), (), "easy")


def generate(n: int, seed: int) -> list[tuple[Drill, Label]]:
    """`n` drills from `seed`. Each drill draws from its own generator, so drill k is the same whatever n is."""
    out = []
    for index in range(n):
        rng = random.Random(f"{seed}:{index}")
        org = _org(rng)
        if rng.random() < NEGATIVE_SHARE:
            data, label = _negative(rng, index, seed, org)
        else:
            data, label = _attack(rng, index, seed, org, rng.random() < DECOY_SHARE / (1 - NEGATIVE_SHARE))
        out.append((Drill.model_validate(data), label))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    labels = []
    for drill, label in generate(args.n, args.seed):
        (args.out / f"{drill.id}.yaml").write_text(
            yaml.safe_dump(drill.model_dump(mode="json", exclude_defaults=True), sort_keys=False, allow_unicode=True),
            encoding="utf-8")
        labels.append(label.__dict__)
    (args.out / "labels.yaml").write_text(yaml.safe_dump(labels, sort_keys=False), encoding="utf-8")
    print(f"wrote {len(labels)} drills to {args.out}")


if __name__ == "__main__":
    main()
