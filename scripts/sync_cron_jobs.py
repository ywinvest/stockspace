#!/usr/bin/env python3
"""GitOps reconciler for syncing .github/schedules.yml to cron-job.org.

Features:
- Static contract validation against .github/workflows/*.yml (file existence,
  workflow_dispatch support, and input schema/choice validation).
- Spec-hash fingerprinting in job titles so a single GET /jobs call detects
  schedule, payload, or rotated GitHub token changes without wasting API quota.
- Safe reconciliation scoped strictly to jobs matching the configured title_prefix.
- Markdown summary output to GITHUB_STEP_SUMMARY when running in GitHub Actions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import yaml

CRONJOB_API_BASE = "https://api.cron-job.org"
GITHUB_API_BASE = "https://api.github.com"
HTTP_METHOD_POST = 1
MUTATION_DELAY_SECONDS = 1.0

WDAY_LABELS = {
    0: "Sun",
    1: "Mon",
    2: "Tue",
    3: "Wed",
    4: "Thu",
    5: "Fri",
    6: "Sat",
    -1: "Every day",
}


class ValidationError(Exception):
    """Raised when .github/schedules.yml fails static contract validation."""


def _validate_int_list(
    values: Any, field: str, min_val: int, max_val: int, job_name: str
) -> list[int]:
    if not isinstance(values, list) or not values:
        raise ValidationError(f"[{job_name}] '{field}' must be a non-empty list of integers.")
    result: list[int] = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValidationError(f"[{job_name}] '{field}' contains non-integer value: {v!r}")
        if v != -1 and not (min_val <= v <= max_val):
            raise ValidationError(
                f"[{job_name}] '{field}' value {v} out of range ({min_val}..{max_val} or -1)."
            )
        result.append(v)
    return sorted(set(result))


def _extract_workflow_dispatch_inputs(workflow_path: Path, job_name: str) -> dict[str, Any]:
    """Parse a workflow YAML and verify it supports workflow_dispatch."""
    if not workflow_path.is_file():
        raise ValidationError(f"[{job_name}] Workflow file not found: {workflow_path}")

    with workflow_path.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f) or {}

    if not isinstance(doc, dict):
        raise ValidationError(f"[{job_name}] Invalid YAML structure in {workflow_path}")

    # PyYAML (YAML 1.1) parses bare `on:` as boolean True.
    triggers = doc.get("on") if "on" in doc else doc.get(True)
    if triggers is None:
        raise ValidationError(f"[{job_name}] Workflow {workflow_path.name} has no 'on' trigger.")

    if isinstance(triggers, str):
        if triggers != "workflow_dispatch":
            raise ValidationError(
                f"[{job_name}] Workflow {workflow_path.name} does not declare workflow_dispatch."
            )
        return {}

    if isinstance(triggers, list):
        if "workflow_dispatch" not in triggers:
            raise ValidationError(
                f"[{job_name}] Workflow {workflow_path.name} does not declare workflow_dispatch."
            )
        return {}

    if isinstance(triggers, dict):
        if "workflow_dispatch" not in triggers:
            raise ValidationError(
                f"[{job_name}] Workflow {workflow_path.name} does not declare workflow_dispatch."
            )
        wd_cfg = triggers.get("workflow_dispatch") or {}
        if not isinstance(wd_cfg, dict):
            return {}
        inputs = wd_cfg.get("inputs") or {}
        return inputs if isinstance(inputs, dict) else {}

    raise ValidationError(f"[{job_name}] Unsupported 'on' trigger format in {workflow_path.name}")


def _normalize_dispatch_inputs(raw_inputs: dict[str, Any] | None) -> dict[str, str]:
    """Convert workflow_dispatch inputs to string values per GitHub REST API spec."""
    if not raw_inputs:
        return {}
    normalized: dict[str, str] = {}
    for k, v in sorted(raw_inputs.items()):
        if isinstance(v, bool):
            normalized[str(k)] = "true" if v else "false"
        else:
            normalized[str(k)] = str(v)
    return normalized


def load_and_validate_config(
    config_path: Path, workflows_dir: Path
) -> tuple[str, str, str, list[dict[str, Any]]]:
    """Load .github/schedules.yml and statically validate every job contract."""
    if not config_path.is_file():
        raise ValidationError(f"Schedule config not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}

    title_prefix = str(cfg.get("title_prefix", "[stockspace]")).strip()
    if not title_prefix:
        raise ValidationError("'title_prefix' must not be empty.")

    default_tz = str(cfg.get("timezone", "Asia/Seoul")).strip()
    default_ref = str(cfg.get("default_ref", "main")).strip()
    raw_jobs = cfg.get("jobs")
    if not isinstance(raw_jobs, list) or not raw_jobs:
        raise ValidationError("'jobs' must be a non-empty list.")

    seen_names: set[str] = set()
    validated_jobs: list[dict[str, Any]] = []

    for idx, job in enumerate(raw_jobs):
        if not isinstance(job, dict):
            raise ValidationError(f"Job entry #{idx} must be a mapping.")

        name = str(job.get("name", "")).strip()
        if not name or not re.fullmatch(r"[A-Za-z0-9._-]+", name):
            raise ValidationError(
                f"Job #{idx} has invalid name {name!r}. Use only letters, digits, '.', '_', '-'."
            )
        if name in seen_names:
            raise ValidationError(f"Duplicate job name in schedules.yml: {name!r}")
        seen_names.add(name)

        workflow = str(job.get("workflow", "")).strip()
        if not workflow:
            raise ValidationError(f"[{name}] Missing 'workflow' filename.")

        wf_inputs_schema = _extract_workflow_dispatch_inputs(workflows_dir / workflow, name)

        raw_inputs = job.get("inputs") or {}
        if not isinstance(raw_inputs, dict):
            raise ValidationError(f"[{name}] 'inputs' must be a mapping.")
        inputs = _normalize_dispatch_inputs(raw_inputs)

        # Validate provided inputs against workflow_dispatch.inputs schema
        for input_key, input_val in inputs.items():
            if input_key not in wf_inputs_schema:
                raise ValidationError(
                    f"[{name}] Input '{input_key}' is not defined in "
                    f"{workflow}'s workflow_dispatch.inputs."
                )
            schema_entry = wf_inputs_schema[input_key] or {}
            if isinstance(schema_entry, dict) and schema_entry.get("type") == "choice":
                options = [str(o) for o in (schema_entry.get("options") or [])]
                if options and input_val not in options:
                    raise ValidationError(
                        f"[{name}] Input '{input_key}={input_val}' not in allowed choices {options}."
                    )

        # Ensure required inputs without defaults are provided
        for req_key, schema_entry in wf_inputs_schema.items():
            if isinstance(schema_entry, dict):
                is_required = bool(schema_entry.get("required", False))
                has_default = "default" in schema_entry
                if is_required and not has_default and req_key not in inputs:
                    raise ValidationError(
                        f"[{name}] Missing required input '{req_key}' for {workflow}."
                    )

        hours = _validate_int_list(job.get("hours"), "hours", 0, 23, name)
        minutes = _validate_int_list(job.get("minutes"), "minutes", 0, 59, name)
        mdays = _validate_int_list(job.get("mdays", [-1]), "mdays", 1, 31, name)
        months = _validate_int_list(job.get("months", [-1]), "months", 1, 12, name)
        wdays = _validate_int_list(job.get("wdays", [-1]), "wdays", 0, 6, name)

        enabled = job.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValidationError(f"[{name}] 'enabled' must be a boolean.")

        validated_jobs.append(
            {
                "name": name,
                "workflow": workflow,
                "ref": str(job.get("ref", default_ref)).strip(),
                "timezone": str(job.get("timezone", default_tz)).strip(),
                "hours": hours,
                "minutes": minutes,
                "mdays": mdays,
                "months": months,
                "wdays": wdays,
                "inputs": inputs,
                "enabled": enabled,
            }
        )

    return title_prefix, default_tz, default_ref, validated_jobs


def format_schedule_human(job: dict[str, Any]) -> str:
    wdays = job["wdays"]
    if wdays == [1, 2, 3, 4, 5]:
        wday_str = "Mon-Fri"
    elif wdays == [-1]:
        wday_str = "Daily"
    else:
        wday_str = ",".join(WDAY_LABELS.get(d, str(d)) for d in wdays)
    hours_str = ",".join(f"{h:02d}" if h >= 0 else "*" for h in job["hours"])
    mins_str = ",".join(f"{m:02d}" if m >= 0 else "*" for m in job["minutes"])
    return f"{wday_str} {hours_str}:{mins_str} ({job['timezone']})"


def build_cronjob_payload(
    job: dict[str, Any],
    repo: str,
    title_prefix: str,
    dispatch_token: str,
) -> tuple[str, dict[str, Any]]:
    """Build the cron-job.org Job payload and its deterministic 8-char spec hash."""
    url = f"{GITHUB_API_BASE}/repos/{repo}/actions/workflows/{job['workflow']}/dispatches"
    body_obj: dict[str, Any] = {"ref": job["ref"]}
    if job["inputs"]:
        body_obj["inputs"] = job["inputs"]
    body_str = json.dumps(body_obj, sort_keys=True, separators=(",", ":"))

    schedule = {
        "timezone": job["timezone"],
        "expiresAt": 0,
        "hours": job["hours"],
        "minutes": job["minutes"],
        "mdays": job["mdays"],
        "months": job["months"],
        "wdays": job["wdays"],
    }

    notification = {
        "onFailure": True,
        "onFailureCount": 1,
        "onSuccess": False,
        "onDisable": True,
    }

    # Include a hash of the dispatch token so rotating GH_WORKFLOW_DISPATCH_TOKEN
    # automatically triggers a PATCH update on every managed job.
    token_fp = hashlib.sha256(dispatch_token.encode("utf-8")).hexdigest()[:16]
    fingerprint_source = {
        "url": url,
        "enabled": job["enabled"],
        "saveResponses": True,
        "requestMethod": HTTP_METHOD_POST,
        "requestTimeout": 30,
        "schedule": schedule,
        "notification": notification,
        "body": body_str,
        "token_fp": token_fp,
    }
    spec_hash = hashlib.sha256(
        json.dumps(fingerprint_source, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:8]

    title = f"{title_prefix} {job['name']} [{spec_hash}]"
    payload = {
        "job": {
            "url": url,
            "enabled": job["enabled"],
            "title": title,
            "saveResponses": True,
            "requestMethod": HTTP_METHOD_POST,
            "requestTimeout": 30,
            "schedule": schedule,
            "notification": notification,
            "extendedData": {
                "headers": {
                    "Authorization": f"Bearer {dispatch_token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                    "Content-Type": "application/json",
                    "User-Agent": "stockspace-cron-dispatcher",
                },
                "body": body_str,
            },
        }
    }
    return spec_hash, payload


def parse_managed_title(title: str, title_prefix: str) -> tuple[str, str | None] | None:
    """Extract (job_name, spec_hash) from a managed cron-job.org title, or None if unmanaged."""
    pattern_with_hash = re.compile(
        rf"^{re.escape(title_prefix)}\s+([A-Za-z0-9._-]+)\s+\[([0-9a-f]{{8}})\]$"
    )
    m = pattern_with_hash.match(title.strip())
    if m:
        return m.group(1), m.group(2)

    pattern_no_hash = re.compile(rf"^{re.escape(title_prefix)}\s+([A-Za-z0-9._-]+)$")
    m = pattern_no_hash.match(title.strip())
    if m:
        return m.group(1), None

    return None


def cronjob_api_request(
    method: str, path: str, api_key: str, payload: dict[str, Any] | None = None
) -> dict[str, Any]:
    url = f"{CRONJOB_API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "stockspace-gitops-sync",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8").strip()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"cron-job.org API {method} {path} failed with HTTP {e.code}: {err_body}"
        ) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"cron-job.org API {method} {path} network error: {e.reason}") from None


def write_step_summary(rows: list[tuple[str, str, str, str, str]], mode: str) -> None:
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        f"## cron-job.org GitOps Sync ({mode})",
        "",
        "| Action | Job | Workflow | Schedule | Details |",
        "|---|---|---|---|---|",
    ]
    for action, name, workflow, sched, details in rows:
        lines.append(f"| `{action}` | `{name}` | `{workflow}` | {sched} | {details} |")
    lines.append("")
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync .github/schedules.yml to cron-job.org")
    parser.add_argument(
        "--config",
        default=".github/schedules.yml",
        help="Path to declarative schedules YAML (default: .github/schedules.yml)",
    )
    parser.add_argument(
        "--workflows-dir",
        default=".github/workflows",
        help="Path to GitHub Actions workflows directory (default: .github/workflows)",
    )
    parser.add_argument(
        "--repo",
        default=os.getenv("GITHUB_REPOSITORY", "ywinvest/stockspace"),
        help="Target GitHub repository in owner/repo format",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only run offline static contract validation against workflow files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute and display the sync plan without mutating cron-job.org",
    )
    args = parser.parse_args()

    try:
        title_prefix, _, _, desired_jobs = load_and_validate_config(
            Path(args.config), Path(args.workflows_dir)
        )
    except ValidationError as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Static contract validation passed for {len(desired_jobs)} scheduled job(s).")
    if args.validate_only:
        rows = [
            ("VALID", j["name"], j["workflow"], format_schedule_human(j), f"enabled={j['enabled']}")
            for j in desired_jobs
        ]
        write_step_summary(rows, "validate-only")
        return 0

    api_key = os.getenv("CRONJOB_ORG_API_KEY", "").strip()
    dispatch_token = os.getenv("GH_WORKFLOW_DISPATCH_TOKEN", "").strip()

    if not api_key or not dispatch_token:
        if args.dry_run:
            print(
                "Secrets CRONJOB_ORG_API_KEY / GH_WORKFLOW_DISPATCH_TOKEN not available; "
                "completed static contract validation only."
            )
            rows = [
                (
                    "VALID",
                    j["name"],
                    j["workflow"],
                    format_schedule_human(j),
                    "remote diff skipped (no secrets)",
                )
                for j in desired_jobs
            ]
            write_step_summary(rows, "dry-run (offline)")
            return 0
        print(
            "ERROR: Both CRONJOB_ORG_API_KEY and GH_WORKFLOW_DISPATCH_TOKEN env vars are required.",
            file=sys.stderr,
        )
        return 1

    # 1. Fetch all existing jobs in a single API call
    remote_resp = cronjob_api_request("GET", "/jobs", api_key)
    remote_jobs = remote_resp.get("jobs") or []

    managed_remote: dict[str, list[dict[str, Any]]] = {}
    for rj in remote_jobs:
        parsed = parse_managed_title(str(rj.get("title", "")), title_prefix)
        if parsed is None:
            continue
        r_name, r_hash = parsed
        rj["_parsed_name"] = r_name
        rj["_parsed_hash"] = r_hash
        managed_remote.setdefault(r_name, []).append(rj)

    summary_rows: list[tuple[str, str, str, str, str]] = []
    desired_names: set[str] = set()
    mutations_done = 0

    # 2. Reconcile CREATE / UPDATE / NOOP
    for job in desired_jobs:
        name = job["name"]
        desired_names.add(name)
        sched_str = format_schedule_human(job)
        spec_hash, payload = build_cronjob_payload(job, args.repo, title_prefix, dispatch_token)

        existing_list = managed_remote.get(name, [])
        if not existing_list:
            action = "WOULD_CREATE" if args.dry_run else "CREATE"
            details = f"hash={spec_hash}"
            if not args.dry_run:
                if mutations_done > 0:
                    time.sleep(MUTATION_DELAY_SECONDS)
                created = cronjob_api_request("PUT", "/jobs", api_key, payload)
                details = f"jobId={created.get('jobId')} hash={spec_hash}"
                mutations_done += 1
            print(f"[{action}] {name} -> {job['workflow']} ({sched_str}) [{details}]")
            summary_rows.append((action, name, job["workflow"], sched_str, details))
            continue

        # Keep the first matching job as primary; clean up any accidental duplicates
        primary = existing_list[0]
        duplicates = existing_list[1:]
        job_id = primary["jobId"]

        needs_update = (
            primary.get("_parsed_hash") != spec_hash
            or bool(primary.get("enabled")) != job["enabled"]
        )

        if needs_update:
            action = "WOULD_UPDATE" if args.dry_run else "UPDATE"
            details = f"jobId={job_id} {primary.get('_parsed_hash')} -> {spec_hash}"
            if not args.dry_run:
                if mutations_done > 0:
                    time.sleep(MUTATION_DELAY_SECONDS)
                cronjob_api_request("PATCH", f"/jobs/{job_id}", api_key, payload)
                mutations_done += 1
            print(f"[{action}] {name} -> {job['workflow']} ({sched_str}) [{details}]")
            summary_rows.append((action, name, job["workflow"], sched_str, details))
        else:
            details = f"jobId={job_id} hash={spec_hash}"
            print(f"[NOOP] {name} -> {job['workflow']} ({sched_str}) [{details}]")
            summary_rows.append(("NOOP", name, job["workflow"], sched_str, details))

        for dup in duplicates:
            dup_id = dup["jobId"]
            dup_action = "WOULD_DELETE" if args.dry_run else "DELETE"
            dup_details = f"duplicate jobId={dup_id}"
            if not args.dry_run:
                if mutations_done > 0:
                    time.sleep(MUTATION_DELAY_SECONDS)
                cronjob_api_request("DELETE", f"/jobs/{dup_id}", api_key)
                mutations_done += 1
            print(f"[{dup_action}] {name} ({dup_details})")
            summary_rows.append((dup_action, name, job["workflow"], "-", dup_details))

    # 3. Reconcile DELETE for removed managed jobs
    for r_name, r_list in sorted(managed_remote.items()):
        if r_name in desired_names:
            continue
        for rj in r_list:
            job_id = rj["jobId"]
            action = "WOULD_DELETE" if args.dry_run else "DELETE"
            details = f"removed from schedules.yml (jobId={job_id})"
            if not args.dry_run:
                if mutations_done > 0:
                    time.sleep(MUTATION_DELAY_SECONDS)
                cronjob_api_request("DELETE", f"/jobs/{job_id}", api_key)
                mutations_done += 1
            print(f"[{action}] {r_name} ({details})")
            summary_rows.append((action, r_name, "-", "-", details))

    mode = "dry-run" if args.dry_run else "apply"
    write_step_summary(summary_rows, mode)
    print(f"Sync ({mode}) finished. Mutations executed: {mutations_done}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
