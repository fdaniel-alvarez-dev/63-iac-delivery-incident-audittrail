from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass
from typing import Any, Iterable

import tomllib


class InputError(RuntimeError):
    pass


@dataclass(frozen=True)
class LoadedInputs:
    examples_dir: pathlib.Path
    controls: dict[str, Any]
    environments: dict[str, dict[str, Any]]
    desired_state: dict[str, Any]
    current_state: dict[str, Any]
    pipeline: dict[str, Any]
    slo: dict[str, Any]
    oncall: dict[str, Any]
    iam: dict[str, Any]
    audit_events: list[dict[str, Any]]


def _read_bytes(path: pathlib.Path) -> bytes:
    try:
        return path.read_bytes()
    except FileNotFoundError as exc:
        raise InputError(f"Missing required input file: {path}") from exc


def load_toml(path: pathlib.Path) -> dict[str, Any]:
    try:
        return tomllib.loads(_read_bytes(path).decode("utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise InputError(f"Invalid TOML: {path}: {exc}") from exc


def load_json(path: pathlib.Path) -> dict[str, Any]:
    try:
        return json.loads(_read_bytes(path).decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON: {path}: {exc}") from exc


def load_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    raw = _read_bytes(path).decode("utf-8").splitlines()
    events: list[dict[str, Any]] = []
    for idx, line in enumerate(raw, start=1):
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise InputError(f"Invalid JSONL: {path}:{idx}: {exc}") from exc
    return events


def _require_keys(obj: dict[str, Any], *, path: str, keys: Iterable[str]) -> None:
    for key in keys:
        if key not in obj:
            raise InputError(f"Missing required key '{key}' in {path}")


def load_inputs(examples_dir: str | os.PathLike[str]) -> LoadedInputs:
    root = pathlib.Path(examples_dir).resolve()
    if not root.exists() or not root.is_dir():
        raise InputError(f"Examples directory does not exist: {root}")

    controls = load_toml(root / "controls.toml")
    _require_keys(controls, path="controls.toml", keys=["thresholds"])
    thresholds = controls.get("thresholds", {})
    if not isinstance(thresholds, dict):
        raise InputError("controls.toml: 'thresholds' must be a table")
    _require_keys(
        thresholds,
        path="controls.toml[thresholds]",
        keys=[
            "max_drift_resources",
            "max_audit_event_age_days",
            "required_pipeline_stages",
            "required_slos",
            "required_runbooks",
        ],
    )

    env_dir = root / "iac" / "environments"
    environments: dict[str, dict[str, Any]] = {}
    for env_path in sorted(env_dir.glob("*.toml")):
        env = load_toml(env_path)
        _require_keys(
            env,
            path=str(env_path.relative_to(root)),
            keys=["name", "terraform_version", "providers", "backend", "required_tags", "change_policy"],
        )
        environments[env["name"]] = env
    if not environments:
        raise InputError(f"No environments found under {env_dir}")

    desired_state = load_json(root / "iac" / "desired_state.json")
    current_state = load_json(root / "iac" / "current_state.json")
    _require_keys(desired_state, path="iac/desired_state.json", keys=["resources"])
    _require_keys(current_state, path="iac/current_state.json", keys=["resources"])

    pipeline = load_json(root / "cicd" / "pipeline.json")
    _require_keys(pipeline, path="cicd/pipeline.json", keys=["name", "stages", "release_strategy"])

    slo = load_toml(root / "operations" / "slo.toml")
    oncall = load_toml(root / "operations" / "oncall.toml")
    _require_keys(slo, path="operations/slo.toml", keys=["service", "slos"])
    _require_keys(oncall, path="operations/oncall.toml", keys=["primary", "secondary", "handoff"])

    iam = load_json(root / "security" / "iam_policies.json")
    _require_keys(iam, path="security/iam_policies.json", keys=["roles"])

    audit_events = load_jsonl(root / "audit" / "audit_log.jsonl")
    if not audit_events:
        raise InputError("Audit log is empty: audit/audit_log.jsonl")

    return LoadedInputs(
        examples_dir=root,
        controls=controls,
        environments=environments,
        desired_state=desired_state,
        current_state=current_state,
        pipeline=pipeline,
        slo=slo,
        oncall=oncall,
        iam=iam,
        audit_events=audit_events,
    )
