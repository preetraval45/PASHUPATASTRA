"""Deploy the API archive to AWS Lambda and expose it on a Function URL.

The demo tier, and only the demo tier. It is a deliberate list of what this does
*not* create, because each absence is what keeps the deployment inside the
always-free allowance rather than the twelve-month one:

* **No VPC.** The function reaches nothing private, so it needs no subnets and
  no NAT gateway — the single most expensive thing an idle AWS account can own.
* **No API Gateway.** A Function URL is HTTPS on its own and is not billed
  separately.
* **No ECR.** A zip archive, not a container image, so no registry storage.
* **No RDS.** State lives in DynamoDB instead, whose free allowance does not
  expire — RDS's dies after twelve months, at which point the deployment either
  starts costing money or starts claiming a durability it no longer has.

State now survives a cold start, so health reports `ok` rather than `degraded`.
It still must not be pointed at anything real: `PASHU_DRY_RUN` stays true and
the environment is not listed in `PASHU_LIVE_ENVIRONMENTS`, so both execution
gates are shut — see docs/SECURITY.md, control 1.

Usage:  python scripts/deploylambda.py --role <arn> [--cors https://example.com]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FUNCTION = "pashupatastra-api"
RUNTIME = "python3.13"
HANDLER = "app.handler.handler"
REGION = "us-east-1"

MEMORY_MB = 1024
"""Lambda bills memory × duration, and a larger size gets proportionally more
CPU. 512 MB imported the app noticeably faster than 256 MB for the same cost per
request; 1024 MB since 2 Nov 2026, when the record of past incidents (tens of
thousands, indexed in memory) joined the models in the same function."""

TIMEOUT_SECONDS = 30


def aws(*args: str, region: str = REGION) -> str:
    result = subprocess.run(
        ["aws", *args, "--region", region, "--output", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"aws {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


DIRECT_LIMIT = 45 * 1024 * 1024
"""Lambda accepts a directly uploaded zip up to 50 MB; above that it must come
from S3. Kushmanda's weights (private, fetched at deploy time) can push the
archive past it."""


def code_source(path: Path, region: str) -> list[str]:
    """`--zip-file` when the archive is small enough, otherwise upload it to a
    private bucket in this account and point Lambda at it."""
    if path.stat().st_size <= DIRECT_LIMIT:
        return ["--zip-file", f"fileb://{path.resolve()}"]
    account = json.loads(aws("sts", "get-caller-identity", region=region))["Account"]
    bucket = f"pashupatastra-deploy-{account}-{region}"
    try:
        aws("s3api", "head-bucket", "--bucket", bucket, region=region)
    except RuntimeError:
        create = ["s3api", "create-bucket", "--bucket", bucket]
        if region != "us-east-1":
            create += ["--create-bucket-configuration", f"LocationConstraint={region}"]
        aws(*create, region=region)
        aws("s3api", "put-public-access-block", "--bucket", bucket, "--public-access-block-configuration",
            "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true",
            region=region)
    key = f"api/{path.name}"
    aws("s3", "cp", str(path), f"s3://{bucket}/{key}", region=region)
    return ["--s3-bucket", bucket, "--s3-key", key]


def exists(function: str, region: str) -> bool:
    try:
        aws("lambda", "get-function", "--function-name", function, region=region)
        return True
    except RuntimeError:
        return False


def environment(cors: list[str]) -> str:
    """The function's environment, plus abuse.ch's Auth-Key when CI has the ABUSECH_AUTH_KEY secret,
    which brings the URLhaus and ThreatFox feeds back (their anonymous exports are gone), and the
    Google sign-in client id when the GOOGLE_CLIENT_ID variable is set."""
    env = json.loads(_environment(cors))
    if os.environ.get("ABUSECH_AUTH_KEY"):
        env["Variables"]["ABUSECH_AUTH_KEY"] = os.environ["ABUSECH_AUTH_KEY"]
    # "Sign in with Google" (app/accounts.py). A public client id, kept as a GitHub variable, not a secret.
    if os.environ.get("GOOGLE_CLIENT_ID"):
        env["Variables"]["PASHU_GOOGLE_CLIENT_ID"] = os.environ["GOOGLE_CLIENT_ID"]
    # Approvals need a platform administrator's session (app/accounts.py); the administrators' account
    # ids come from the PLATFORM_ADMINS variable, comma-separated. With none listed, nobody can approve,
    # which fails closed.
    env["Variables"]["PASHU_APPROVALS_REQUIRE_ADMIN"] = "true"
    admins = [a.strip() for a in os.environ.get("PLATFORM_ADMINS", "").split(",") if a.strip()]
    env["Variables"]["PASHU_PLATFORM_ADMINS"] = json.dumps(admins)
    # Password-reset emails through Amazon SES (app/mail.py): an SES-verified sender, as a GitHub variable.
    if os.environ.get("EMAIL_FROM"):
        env["Variables"]["PASHU_EMAIL_FROM"] = os.environ["EMAIL_FROM"]
    return json.dumps(env)


def _environment(cors: list[str]) -> str:
    return json.dumps(
        {
            "Variables": {
                "PASHU_ENVIRONMENT": "dev",
                # Both execution gates shut. Neither is enough on its own.
                "PASHU_DRY_RUN": "true",
                "PASHU_LIVE_ENVIRONMENTS": "[]",
                # Empty rather than absent: `connect` treats an empty URL as
                # "no database configured" and falls back immediately, instead
                # of spending the connect timeout on every request.
                "PASHU_DATABASE_URL": "",
                # The durable store. With this set, `backend.durable()` chooses
                # DynamoDB and never dials Postgres at all.
                "PASHU_DYNAMO_TABLE": "pashupatastra",
                # Which slice of that table is the deployed console's. One table
                # holds every environment because DynamoDB's free allowance is
                # per account, so a second table would take capacity from this
                # one rather than add any. Stated explicitly here even though it
                # matches the default: this is the value that keeps a local run
                # out of the deployed data, and it should be readable at the
                # place the deployment is configured.
                "PASHU_DYNAMO_NAMESPACE": "prod",
                "PASHU_DEMO_SEED": "true",
                # The console lists what is happening in the world now, built from the
                # stored feeds; the seeded scenarios remain only as training drills.
                "PASHU_LIVE_INCIDENTS": "true",
                "PASHU_WEB_SOURCES": "wikipedia,searxng" if os.environ.get("PASHU_WEB_SEARCH_URL") else "wikipedia",
                **({"PASHU_WEB_SEARCH_URL": os.environ["PASHU_WEB_SEARCH_URL"]}
                   if os.environ.get("PASHU_WEB_SEARCH_URL") else {}),
                # The site is a blue-team console, so it is offered blue-team
                # actions. A filter on the view, not a second registry — every
                # action stays resolvable so a plan's rollback cannot vanish.
                "PASHU_ACTION_DOMAIN": "security",
                # The model, and the key that reaches it. Both come from this
                # machine's environment and neither is written down here: a key
                # in a tracked file is a key in the history, and history is
                # forever even after the file is fixed.
                **_model_env(),
                "PASHU_CORS_ORIGINS": json.dumps(cors),
            }
        }
    )


def _key_already_deployed() -> str:
    """The key currently on the function, if any.

    `update-function-configuration` **replaces** the environment block rather
    than merging into it, so a deploy run from a shell without
    `PASHU_MODEL_API_KEY` silently wipes the key that was there and the console
    falls back to the stub. That is not hypothetical: five deploys on
    24 August 2026 took the assistant down without a single one failing, because
    every other check on the site kept passing — the chat says "unavailable",
    which reads like a provider outage rather than like a deploy that dropped a
    variable.

    Carrying the deployed key forward makes the destructive case the one that
    has to be asked for. Wiping it is still possible with
    `PASHU_MODEL_PROVIDER=echo`, which is explicit.
    """
    try:
        out = subprocess.run(
            [
                "aws", "lambda", "get-function-configuration",
                "--function-name", os.environ.get("PASHU_FUNCTION", "pashupatastra-api"),
                "--region", os.environ.get("AWS_REGION", "us-east-1"),
                "--query", "Environment.Variables.PASHU_MODEL_API_KEY",
                "--output", "text",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    found = (out.stdout or "").strip()
    if out.returncode != 0 or found in ("", "None"):
        return ""
    print("  carrying forward the model key already on the function")
    return found


def _model_env() -> dict[str, str]:
    """Model settings for the deployed function, read from this environment.

    Falls back to the key already deployed, and only then to the deterministic
    stub. A deploy that forgets the key used to ship a console whose chat says
    it is not configured — honest, but indistinguishable from an outage, and
    silently caused by every unrelated deploy.
    """
    # The owner's decision (18 Oct 2026): Sati answers from its own models only.
    # `sati` needs no key and no endpoint, and no third-party key is carried
    # forward onto the function once it is chosen.
    if os.environ.get("PASHU_MODEL_PROVIDER") == "sati":
        return {"PASHU_MODEL_PROVIDER": "sati", "PASHU_MODEL_ID": "sati-brahmacharini-serve-v0"}

    key = os.environ.get("PASHU_MODEL_API_KEY", "") or _key_already_deployed()
    if not key:
        return {"PASHU_MODEL_PROVIDER": "echo"}

    env = {
        "PASHU_MODEL_PROVIDER": os.environ.get("PASHU_MODEL_PROVIDER", "openai-compat"),
        "PASHU_MODEL_ID": os.environ.get("PASHU_MODEL_ID", "openai/gpt-oss-20b"),
        "PASHU_MODEL_API_KEY": key,
    }
    # Set once Ollama is up on the always-free box. Until then there is one
    # provider, and a rate limit is a rate limit rather than a slower answer.
    fallback = os.environ.get("PASHU_FALLBACK_BASE_URL")
    if fallback:
        env["PASHU_MODEL_PROVIDER"] = "failover"
        env["PASHU_FALLBACK_BASE_URL"] = fallback
        env["PASHU_FALLBACK_MODEL"] = os.environ.get("PASHU_FALLBACK_MODEL", "qwen2.5:7b")
    return env


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", required=True, help="execution role ARN")
    parser.add_argument("--zip", default=str(ROOT / "dist" / "api.zip"))
    parser.add_argument("--function", default=FUNCTION)
    parser.add_argument("--region", default=REGION)
    parser.add_argument(
        "--cors",
        action="append",
        required=True,
        help="allowed browser origin; repeatable. The dashboard's origin must be listed.",
    )
    args = parser.parse_args()

    archive = f"fileb://{Path(args.zip).resolve()}"
    origins = args.cors
    if "*" in origins:
        # docs/DEPLOYMENT.md: the API is a public-internet endpoint and
        # `cors_origins` is set per environment. A wildcard is never
        # acceptable, including on the demo tier — it is the deployment most
        # likely to be copied as a starting point.
        parser.error("a CORS wildcard is not an acceptable origin; name the dashboard's origin")

    if exists(args.function, args.region):
        aws("lambda", "update-function-code",
            "--function-name", args.function, *code_source(Path(args.zip), args.region), region=args.region)
        aws("lambda", "wait", "function-updated", "--function-name", args.function,
            region=args.region)
        aws("lambda", "update-function-configuration",
            "--function-name", args.function,
            "--environment", environment(origins),
            "--memory-size", str(MEMORY_MB),
            "--timeout", str(TIMEOUT_SECONDS),
            region=args.region)
    else:
        aws("lambda", "create-function",
            "--function-name", args.function,
            "--runtime", RUNTIME,
            "--role", args.role,
            "--handler", HANDLER,
            "--zip-file", archive,
            "--environment", environment(origins),
            "--memory-size", str(MEMORY_MB),
            "--timeout", str(TIMEOUT_SECONDS),
            "--tags", "Project=pashupatastra,Environment=dev,ManagedBy=cli",
            region=args.region)

    aws("lambda", "wait", "function-updated", "--function-name", args.function,
        region=args.region)

    # CORS is configured on the Function URL as well as in the app. The URL layer
    # answers the preflight before the handler is ever invoked, so a mismatch
    # here fails the browser request while every curl against it succeeds.
    cors_config = json.dumps(
        {
            "AllowOrigins": origins,
            # PUT, PATCH, DELETE and the Authorization header carry signed-in requests (accounts.py).
            "AllowMethods": ["GET", "POST", "PUT", "PATCH", "DELETE"],
            "AllowHeaders": ["content-type", "authorization"],
            "MaxAge": 3600,
        }
    )
    try:
        url = json.loads(
            aws("lambda", "create-function-url-config",
                "--function-name", args.function,
                "--auth-type", "NONE",
                "--cors", cors_config,
                region=args.region)
        )
    except RuntimeError:
        url = json.loads(
            aws("lambda", "update-function-url-config",
                "--function-name", args.function,
                "--auth-type", "NONE",
                "--cors", cors_config,
                region=args.region)
        )

    # Without this the Function URL returns 403: the URL's auth type says "no
    # IAM check", but the function's own resource policy still has to allow the
    # public principal to invoke it.
    try:
        aws("lambda", "add-permission",
            "--function-name", args.function,
            "--statement-id", "function-url-public",
            "--action", "lambda:InvokeFunctionUrl",
            "--principal", "*",
            "--function-url-auth-type", "NONE",
            region=args.region)
    except RuntimeError:
        pass  # already granted

    print(url["FunctionUrl"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
