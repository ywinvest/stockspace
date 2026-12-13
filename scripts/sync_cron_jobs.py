#!/usr/bin/env python3
"""GitOps reconciler for syncing .github/schedules.yml to cron-job.org."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

RANGES = {"hours": (0, 23), "minutes": (0, 59), "mdays": (1, 31), "months": (1, 12), "wdays": (0, 6)}
WDAYS = {0: "Sun", 1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", -1: "Every day"}


class JobSpec(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    workflow: str = Field(min_length=1)
    ref: str | None = None
    timezone: str | None = None
    hours: list[int] = Field(min_length=1)
    minutes: list[int] = Field(min_length=1)
    mdays: list[int] = Field(default=[-1], min_length=1)
    months: list[int] = Field(default=[-1], min_length=1)
    wdays: list[int] = Field(default=[-1], min_length=1)
    inputs: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True

    @field_validator("hours", "minutes", "mdays", "months", "wdays")
    @classmethod
    def check_schedule_range(cls, values: list[int], info: Any) -> list[int]:
        lo, hi = RANGES[info.field_name]
        for v in values:
            if v != -1 and not (lo <= v <= hi):
                raise ValueError(f"{info.field_name} value {v} out of range ({lo}..{hi} or -1)")
        return sorted(set(values))

    @property
    def dispatch_inputs(self) -> dict[str, str]:
        return {
            str(k): ("true" if v else "false") if isinstance(v, bool) else str(v)
            for k, v in sorted(self.inputs.items())
        }

    def human_schedule(self) -> str:
        w = "Mon-Fri" if self.wdays == [1, 2, 3, 4, 5] else (
            "Daily" if self.wdays == [-1] else ",".join(WDAYS[d] for d in self.wdays)
        )
        h = ",".join(f"{x:02d}" if x >= 0 else "*" for x in self.hours)
        m = ",".join(f"{x:02d}" if x >= 0 else "*" for x in self.minutes)
        return f"{w} {h}:{m} ({self.timezone})"


class ScheduleConfig(BaseModel):
    title_prefix: str = Field(default="[stockspace]", min_length=1)
    timezone: str = "Asia/Seoul"
    default_ref: str = "main"
    jobs: list[JobSpec] = Field(min_length=1)

    @model_validator(mode="after")
    def finalize(self) -> ScheduleConfig:
        names = [j.name for j in self.jobs]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate job names found in schedules.yml")
        for job in self.jobs:
            job.timezone = job.timezone or self.timezone
            job.ref = job.ref or self.default_ref
        return self


def validate_workflows(cfg: ScheduleConfig, workflows_dir: Path) -> None:
    """Verify every scheduled workflow exists and accepts its configured inputs."""
    for job in cfg.jobs:
        wf_path = workflows_dir / job.workflow
        if not wf_path.is_file():
            raise ValueError(f"[{job.name}] Workflow file not found: {wf_path}")
        doc = yaml.safe_load(wf_path.read_text(encoding="utf-8")) or {}
        triggers = doc.get("on") if "on" in doc else doc.get(True)  # YAML 1.1 parses `on:` as True
        has_wd = (
            triggers == "workflow_dispatch"
            or (isinstance(triggers, list) and "workflow_dispatch" in triggers)
            or (isinstance(triggers, dict) and "workflow_dispatch" in triggers)
        )
        if not has_wd:
            raise ValueError(f"[{job.name}] {job.workflow} does not declare workflow_dispatch")

        wd_cfg = triggers.get("workflow_dispatch") if isinstance(triggers, dict) else {}
        schema = (wd_cfg or {}).get("inputs") or {}
        inputs = job.dispatch_inputs

        for k, v in inputs.items():
            if k not in schema:
                raise ValueError(f"[{job.name}] Input '{k}' not defined in {job.workflow}")
            entry = schema[k] or {}
            if entry.get("type") == "choice" and v not in [str(o) for o in entry.get("options", [])]:
                raise ValueError(f"[{job.name}] Input '{k}={v}' not in {entry.get('options')}")
        for k, entry in schema.items():
            if isinstance(entry, dict) and entry.get("required") and "default" not in entry and k not in inputs:
                raise ValueError(f"[{job.name}] Missing required input '{k}' for {job.workflow}")


def build_payload(job: JobSpec, repo: str, prefix: str, token: str) -> tuple[str, dict[str, Any]]:
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{job.workflow}/dispatches"
    body_obj: dict[str, Any] = {"ref": job.ref}
    if job.dispatch_inputs:
        body_obj["inputs"] = job.dispatch_inputs
    body_str = json.dumps(body_obj, sort_keys=True, separators=(",", ":"))

    schedule = {
        "timezone": job.timezone, "expiresAt": 0,
        "hours": job.hours, "minutes": job.minutes,
        "mdays": job.mdays, "months": job.months, "wdays": job.wdays,
    }
    notification = {"onFailure": True, "onFailureCount": 1, "onSuccess": False, "onDisable": True}
    fp_data = {
        "url": url, "enabled": job.enabled, "schedule": schedule,
        "notification": notification, "body": body_str,
        "token_fp": hashlib.sha256(token.encode()).hexdigest()[:16],
    }
    spec_hash = hashlib.sha256(json.dumps(fp_data, sort_keys=True).encode()).hexdigest()[:8]
    payload = {
        "job": {
            "url": url, "enabled": job.enabled, "title": f"{prefix} {job.name} [{spec_hash}]",
            "saveResponses": True, "requestMethod": 1, "requestTimeout": 30,
            "schedule": schedule, "notification": notification,
            "extendedData": {
                "headers": {
                    "Authorization": f"Bearer {token}",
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


def write_summary(rows: list[tuple[str, str, str, str, str]], mode: str) -> None:
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        table = [
            f"## cron-job.org GitOps Sync ({mode})\n",
            "| Action | Job | Workflow | Schedule | Details |",
            "|---|---|---|---|---|",
            *(f"| `{a}` | `{n}` | `{w}` | {s} | {d} |" for a, n, w, s, d in rows),
        ]
        with Path(path).open("a", encoding="utf-8") as f:
            f.write("\n".join(table) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync .github/schedules.yml to cron-job.org")
    ap.add_argument("--config", default=".github/schedules.yml")
    ap.add_argument("--workflows-dir", default=".github/workflows")
    ap.add_argument("--repo", default=os.getenv("GITHUB_REPOSITORY", "ywinvest/stockspace"))
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = ScheduleConfig.model_validate(yaml.safe_load(Path(args.config).read_text(encoding="utf-8")))
    validate_workflows(cfg, Path(args.workflows_dir))
    print(f"Static validation passed for {len(cfg.jobs)} job(s).")

    api_key = os.getenv("CRONJOB_ORG_API_KEY", "").strip()
    gh_token = os.getenv("GH_WORKFLOW_DISPATCH_TOKEN", "").strip()
    if args.validate_only or (args.dry_run and (not api_key or not gh_token)):
        rows = [("VALID", j.name, j.workflow, j.human_schedule(), f"enabled={j.enabled}") for j in cfg.jobs]
        write_summary(rows, "validate-only" if args.validate_only else "dry-run (offline)")
        return 0
    if not api_key or not gh_token:
        print("ERROR: CRONJOB_ORG_API_KEY and GH_WORKFLOW_DISPATCH_TOKEN are required.", file=sys.stderr)
        return 1

    title_re = re.compile(rf"^{re.escape(cfg.title_prefix)}\s+([A-Za-z0-9._-]+)(?:\s+\[([0-9a-f]{{8}})\])?$")
    rows: list[tuple[str, str, str, str, str]] = []
    mutations = 0

    def mutate(client: httpx.Client, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        nonlocal mutations
        if mutations > 0:
            time.sleep(1.0)
        resp = client.request(method, path, **kwargs)
        resp.raise_for_status()
        mutations += 1
        return resp.json() if resp.content else {}

    with httpx.Client(
        base_url="https://api.cron-job.org",
        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "stockspace-gitops-sync"},
        timeout=20.0,
    ) as client:
        remote: dict[str, list[dict[str, Any]]] = {}
        for rj in client.get("/jobs").raise_for_status().json().get("jobs", []):
            if m := title_re.match(str(rj.get("title", "")).strip()):
                rj["_hash"] = m.group(2)
                remote.setdefault(m.group(1), []).append(rj)

        for job in cfg.jobs:
            spec_hash, payload = build_payload(job, args.repo, cfg.title_prefix, gh_token)
            sched = job.human_schedule()
            existing = remote.pop(job.name, [])

            if not existing:
                act = "WOULD_CREATE" if args.dry_run else "CREATE"
                res = {} if args.dry_run else mutate(client, "PUT", "/jobs", json=payload)
                info = f"jobId={res.get('jobId')} hash={spec_hash}" if res else f"hash={spec_hash}"
            else:
                primary, dups = existing[0], existing[1:]
                jid = primary["jobId"]
                if primary["_hash"] != spec_hash or bool(primary.get("enabled")) != job.enabled:
                    act = "WOULD_UPDATE" if args.dry_run else "UPDATE"
                    if not args.dry_run:
                        mutate(client, "PATCH", f"/jobs/{jid}", json=payload)
                    info = f"jobId={jid} {primary['_hash']} -> {spec_hash}"
                else:
                    act, info = "NOOP", f"jobId={jid} hash={spec_hash}"
                for dup in dups:
                    d_act = "WOULD_DELETE" if args.dry_run else "DELETE"
                    if not args.dry_run:
                        mutate(client, "DELETE", f"/jobs/{dup['jobId']}")
                    rows.append((d_act, job.name, job.workflow, "-", f"duplicate jobId={dup['jobId']}"))

            print(f"[{act}] {job.name} -> {job.workflow} ({sched}) [{info}]")
            rows.append((act, job.name, job.workflow, sched, info))

        for name, orphans in sorted(remote.items()):
            for rj in orphans:
                act = "WOULD_DELETE" if args.dry_run else "DELETE"
                if not args.dry_run:
                    mutate(client, "DELETE", f"/jobs/{rj['jobId']}")
                info = f"removed (jobId={rj['jobId']})"
                print(f"[{act}] {name} [{info}]")
                rows.append((act, name, "-", "-", info))

    write_summary(rows, "dry-run" if args.dry_run else "apply")
    print(f"Sync complete. Mutations: {mutations}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
