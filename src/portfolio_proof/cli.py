from __future__ import annotations

import argparse
import pathlib
import sys

from . import __doc__ as pkg_doc
from .checks import (
    check_audit_trail,
    check_drift,
    check_iac_consistency,
    check_iam_least_privilege,
    check_pipeline,
    check_slo_and_oncall,
    required_runbooks_present,
)
from .io import InputError, load_inputs
from .model import Severity, ValidationResult
from .reporting import write_findings_json, write_report_md


def _run_all_checks(examples_dir: pathlib.Path):
    loaded = load_inputs(examples_dir)
    thresholds = loaded.controls["thresholds"]

    findings = []
    findings.extend(check_iac_consistency(loaded.environments))
    findings.extend(
        check_drift(
            loaded.desired_state,
            loaded.current_state,
            max_drift=int(thresholds.get("max_drift_resources", 0)),
        )
    )
    findings.extend(
        check_pipeline(
            loaded.pipeline,
            required_stages=thresholds.get("required_pipeline_stages", []),
        )
    )
    findings.extend(check_slo_and_oncall(loaded.slo, loaded.oncall, required_slos=thresholds.get("required_slos", [])))
    findings.extend(check_iam_least_privilege(loaded.iam))
    findings.extend(
        check_audit_trail(
            loaded.audit_events,
            max_event_age_days=int(thresholds.get("max_audit_event_age_days", 3650)),
        )
    )
    findings.extend(required_runbooks_present(thresholds.get("required_runbooks", [])))
    return loaded, findings


def _to_validation_result(findings) -> ValidationResult:
    bad = [f for f in findings if f.severity in {Severity.CRITICAL, Severity.HIGH}]
    ok = len(bad) == 0
    exit_code = 0 if ok else 2
    summary = f"{len(findings)} findings ({len(bad)} high/critical)"
    return ValidationResult(ok=ok, exit_code=exit_code, summary=summary, findings=findings)


def cmd_report(args: argparse.Namespace) -> int:
    loaded, findings = _run_all_checks(pathlib.Path(args.examples_dir))
    result = _to_validation_result(findings)

    artifacts_dir = pathlib.Path(args.artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    report_path = artifacts_dir / "report.md"
    findings_path = artifacts_dir / "findings.json"

    write_report_md(report_path, result)
    write_findings_json(findings_path, result.findings)

    if args.print_path:
        rel = report_path.resolve()
        print(str(rel))

    if not args.quiet:
        print(result.summary)
        print(f"wrote: {report_path}")
        print(f"wrote: {findings_path}")
        print(f"examples: {loaded.examples_dir}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    _, findings = _run_all_checks(pathlib.Path(args.examples_dir))
    result = _to_validation_result(findings)
    if not args.quiet:
        print(result.summary)
        for f in result.findings:
            if f.severity in {Severity.CRITICAL, Severity.HIGH}:
                print(f"{f.severity} {f.finding_id}: {f.title}")
    return result.exit_code


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--examples-dir", default="examples", help="Directory containing sample inputs (default: examples).")
    common.add_argument("--artifacts-dir", default="artifacts", help="Output directory (default: artifacts).")

    p = argparse.ArgumentParser(
        prog="portfolio_proof",
        description=(pkg_doc or "").strip() or "Deterministic portfolio analyzer.",
    )

    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser(
        "report",
        help="Generate artifacts/report.md and artifacts/findings.json",
        parents=[common],
    )
    r.add_argument("--quiet", action="store_true", help="Suppress console output.")
    r.add_argument("--print-path", action="store_true", help="Print absolute path to report.md.")
    r.set_defaults(func=cmd_report)

    v = sub.add_parser("validate", help="Exit non-zero if key controls are violated", parents=[common])
    v.add_argument("--quiet", action="store_true", help="Suppress console output.")
    v.set_defaults(func=cmd_validate)

    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = build_parser()
    try:
        args = p.parse_args(argv)
        return int(args.func(args))
    except InputError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
