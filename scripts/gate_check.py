#!/usr/bin/env python3
"""Validate preflight, claim trace, structured gate verdicts, and repair ledger."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from common import load_json, read_text, sha256_file, utc_now, write_json_atomic


GATE_DOMAINS = {
    "mathproof": "Z3",
    "cross": "Z4",
    "rubric": "Z4",
    "repair": "Z4",
    "format": "Z5",
    "verify": "Z5",
    "delivery": "Z5",
}
GATES = tuple(GATE_DOMAINS)
VALID_STATUSES = {"pass", "fail", "blocked", "not_applicable"}
VALID_CHECK_STATUSES = {"pass", "fail", "blocked", "not_applicable"}
VALID_DISPOSITIONS = {"open", "reopened", "fixed", "not_reproduced", "deferred", "out_of_scope"}
RESOLVED_DISPOSITIONS = {"fixed", "not_reproduced", "out_of_scope"}
VALID_GATE_PROFILES = {"integrated", "legacy"}
NO_PAGE_CAP = re.compile(
    r"(no\s+(?:hard\s+)?(?:page\s+)?(?:cap|limit)|uncapped|not_applicable|无(?:页数)?上限|不限页数|不设页数上限)",
    re.IGNORECASE,
)
PAGE_COUNT = re.compile(r"\d+\s*(?:页|pages?|pp?\b)", re.IGNORECASE)
VALID_CLAIM_TYPES = {
    "definition",
    "assumption",
    "method",
    "formula",
    "numeric_result",
    "qualitative_conclusion",
    "limitation",
}
REQUIRED_GATE_INPUTS = {
    "mathproof": (
        "work/MATH_WORKLOG.md",
        "paper/CLAIM_TRACE.json",
        "model/MODEL_CONTRACT.json",
        "RESULTS.json",
        "paper/main.tex",
    ),
    "cross": (
        "paper/CLAIM_TRACE.json",
        "figures/FIGURES.json",
        "paper/main.tex",
    ),
    "rubric": ("paper/main.tex",),
    "repair": (
        "audit/verdicts/mathproof.json",
        "audit/verdicts/cross.json",
        "audit/verdicts/rubric.json",
        "audit/REPAIR_LEDGER.jsonl",
    ),
    "format": (
        "analysis/FORMAT_AUTHORITY.json",
        "analysis/COMPETITION_REQUIREMENTS.json",
        "paper/main.tex",
    ),
    "verify": (
        "paper/main.tex",
        "paper/main.pdf",
        "paper/COMPILE_REPORT.md",
    ),
    "delivery": (
        "paper/main.pdf",
        "references/SIMILARITY_AUDIT.json",
        "audit/verdicts/verify.json",
    ),
}


def _row(name: str, passed: bool, **extra: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"name": name, "passed": bool(passed)}
    row.update(extra)
    return row


def _relative_file(root: Path, value: Any) -> tuple[Path | None, str]:
    text = str(value or "").strip()
    if not text:
        return None, ""
    relative = Path(text)
    if relative.is_absolute():
        return None, ""
    root_resolved = root.resolve()
    candidate = (root_resolved / relative).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        return None, ""
    return candidate, relative.as_posix()


def gate_profile(root: Path) -> str:
    state = load_json(root / "PROJECT_STATE.json")
    if not isinstance(state, dict):
        return "legacy"
    value = str(state.get("gate_profile") or "legacy").strip().lower()
    return value if value in VALID_GATE_PROFILES else "invalid"


def _has_nonempty_values(value: Any) -> bool:
    if not isinstance(value, list):
        return False
    for item in value:
        if isinstance(item, dict):
            if item:
                return True
        elif str(item).strip():
            return True
    return False


def preflight_checks(root: Path) -> list[dict[str, Any]]:
    path = root / "analysis" / "EXECUTION_PREFLIGHT.json"
    data = load_json(path)
    if not isinstance(data, dict):
        return [_row("execution preflight exists and is readable", False, path=str(path))]

    checks: list[dict[str, Any]] = [_row("execution preflight exists and is readable", True, path=str(path))]
    required = data.get("required_items")
    required_rows = required if isinstance(required, list) else []
    required_ids = [
        str(item.get("id") or "").strip()
        for item in required_rows
        if isinstance(item, dict) and str(item.get("id") or "").strip()
    ]
    checks.append(
        _row(
            "execution preflight lists required user information",
            bool(required_rows)
            and len(required_ids) == len(required_rows)
            and len(set(required_ids)) == len(required_ids),
            detail=f"{len(required_rows)} required items",
        )
    )
    user_response = str(data.get("user_response") or "").strip()
    checks.append(
        _row(
            "execution preflight was presented to the user",
            data.get("assistant_prompted_user") is True,
            detail=data.get("questions_for_user", []),
        )
    )
    checks.append(
        _row(
            "user answered or supplied the required preflight information",
            data.get("user_answered") is True and bool(user_response),
            detail=user_response,
        )
    )

    unresolved: list[str] = []
    for item in required_rows:
        if not isinstance(item, dict):
            unresolved.append("invalid-item")
            continue
        item_id = str(item.get("id") or "unnamed")
        status = str(item.get("status") or "missing")
        evidence = item.get("evidence")
        has_evidence = _has_nonempty_values(evidence)
        reason = str(item.get("reason") or "").strip()
        if status == "provided" and has_evidence:
            continue
        if status == "not_applicable" and reason:
            continue
        unresolved.append(item_id)
    missing_required = data.get("missing_required")
    if isinstance(missing_required, list):
        unresolved.extend(str(item) for item in missing_required)
    unresolved = sorted(set(unresolved))
    checks.append(
        _row(
            "execution preflight has no unresolved mandatory items",
            not unresolved,
            detail=unresolved,
        )
    )

    page_item = next(
        (item for item in required_rows if isinstance(item, dict) and item.get("id") == "paper_page_target"),
        None,
    )
    if page_item is None:
        checks.append(
            _row(
                "execution preflight records a paper page target",
                True,
                detail="legacy preflight without paper_page_target",
            )
        )
    else:
        page_status = str(page_item.get("status") or "missing")
        page_evidence = page_item.get("evidence")
        page_text = " ".join(str(value) for value in page_evidence) if isinstance(page_evidence, list) else str(page_evidence or "")
        page_reason = str(page_item.get("reason") or "").strip()
        page_ok = (
            page_status == "provided"
            and (bool(PAGE_COUNT.search(page_text)) or bool(NO_PAGE_CAP.search(page_text)))
        ) or (page_status == "not_applicable" and bool(page_reason))
        checks.append(
            _row(
                "execution preflight records a paper page target",
                page_ok,
                detail={"status": page_status, "evidence": page_text, "reason": page_reason},
            )
        )

    status = str(data.get("status") or "")
    limitations = data.get("limitations")
    status_ok = status in {"ready", "ready_with_limitations"}
    if status == "ready_with_limitations":
        status_ok = status_ok and isinstance(limitations, list) and bool(limitations)
    checks.append(
        _row(
            "execution preflight status is ready",
            status_ok,
            detail={"status": status, "limitations": limitations if isinstance(limitations, list) else []},
        )
    )
    return checks


def preflight_ready(root: Path) -> bool:
    return all(check.get("passed") for check in preflight_checks(root))


def _anchor_parts(value: Any) -> tuple[str, str]:
    if isinstance(value, dict):
        return str(value.get("path") or "").strip(), str(value.get("anchor") or "").strip()
    if isinstance(value, str) and "#" in value:
        path, anchor = value.split("#", 1)
        return path.strip(), anchor.strip()
    return "", ""


def _json_pointer_resolves(document: Any, pointer: str) -> bool:
    value = pointer.strip()
    if value.startswith("#"):
        value = value[1:]
    if value in {"", "/"}:
        return document is not None
    if value.startswith("/"):
        value = value[1:]
    current = document
    for raw_token in value.split("/"):
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            if token not in current:
                return False
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or int(token) >= len(current):
                return False
            current = current[int(token)]
        else:
            return False
    return True


def _heading_slug(value: str) -> str:
    return re.sub(r"[^\w]+", "-", value.casefold(), flags=re.UNICODE).strip("-")


def _anchor_resolves(path: Path, anchor: str) -> bool:
    anchor = anchor.strip()
    if not anchor:
        return False
    if path.suffix.lower() == ".json":
        return _json_pointer_resolves(load_json(path), anchor)

    text = read_text(path)
    if not text.strip():
        return False

    line_match = re.fullmatch(r"(?:#?L|#?line[:.-])(\d+)", anchor, flags=re.IGNORECASE)
    if line_match:
        line_number = int(line_match.group(1))
        return 1 <= line_number <= len(text.splitlines())

    probe = anchor[1:].strip() if anchor.startswith("#") else anchor
    if probe and probe.casefold() in text.casefold():
        return True

    probe_slug = _heading_slug(probe)
    if probe_slug:
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                if probe_slug == _heading_slug(heading):
                    return True
    return False


def claim_trace_checks(root: Path) -> list[dict[str, Any]]:
    path = root / "paper" / "CLAIM_TRACE.json"
    data = load_json(path)
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("claims"), list):
        return [_row("claim trace exists with schema version 1", False, path=str(path))]

    checks: list[dict[str, Any]] = [
        _row("claim trace exists with schema version 1", True, path=str(path))
    ]
    claims = [item for item in data["claims"] if isinstance(item, dict)]
    checks.append(_row("claim trace contains claims", bool(claims), detail=len(claims)))

    ids: list[str] = []
    invalid: list[str] = []
    evidence_errors: list[str] = []
    authority_gaps: list[str] = []
    for index, claim in enumerate(claims):
        claim_id = str(claim.get("id") or "").strip()
        if not claim_id:
            invalid.append(f"claim[{index}]:missing-id")
        else:
            ids.append(claim_id)
        claim_type = str(claim.get("claim_type") or "").strip()
        if claim_type not in VALID_CLAIM_TYPES:
            invalid.append(f"{claim_id or index}:invalid-type:{claim_type}")
        paper_path, paper_anchor = _anchor_parts(claim.get("paper_anchor"))
        paper_file, paper_rel = _relative_file(root, paper_path)
        if (
            paper_file is None
            or not paper_file.is_file()
            or not paper_anchor
            or not _anchor_resolves(paper_file, paper_anchor)
        ):
            invalid.append(f"{claim_id or index}:invalid-paper-anchor")

        evidence_rows = claim.get("evidence")
        evidence = evidence_rows if isinstance(evidence_rows, list) else []
        if not evidence:
            evidence_errors.append(f"{claim_id or index}:missing-evidence")
        resolved_evidence: list[str] = []
        for item in evidence:
            evidence_path, evidence_anchor = _anchor_parts(item)
            evidence_file, evidence_rel = _relative_file(root, evidence_path)
            if (
                evidence_file is None
                or not evidence_file.is_file()
                or not evidence_anchor
                or not _anchor_resolves(evidence_file, evidence_anchor)
            ):
                evidence_errors.append(f"{claim_id or index}:invalid-evidence:{evidence_path}")
            else:
                resolved_evidence.append(evidence_rel.lower())

        if claim_type == "numeric_result" and not any(
            item in {"results.json", "results.md"} for item in resolved_evidence
        ):
            authority_gaps.append(f"{claim_id or index}:numeric_result-needs-RESULTS")
        if claim_type in {"method", "formula"} and not any(
            item.endswith("model_contract.json") or item.startswith("code/") for item in resolved_evidence
        ):
            authority_gaps.append(f"{claim_id or index}:method-or-formula-needs-model-or-code")

    duplicate_ids = sorted({item for item in ids if ids.count(item) > 1})
    if duplicate_ids:
        invalid.extend(f"duplicate-id:{item}" for item in duplicate_ids)
    checks.append(
        _row(
            "claim identifiers, types, and paper anchors are valid",
            not invalid,
            detail=invalid[:40],
        )
    )
    checks.append(
        _row(
            "every claim has resolvable evidence anchors",
            not evidence_errors,
            detail=evidence_errors[:40],
        )
    )
    checks.append(
        _row(
            "numeric, method, and formula claims map to authoritative artifacts",
            not authority_gaps,
            detail=authority_gaps[:40],
        )
    )
    return checks


def _load_ledger(root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    path = root / "audit" / "REPAIR_LEDGER.jsonl"
    if not path.is_file():
        return [], [_row("repair ledger exists", False, path=str(path))]

    entries: list[dict[str, Any]] = []
    invalid_json: list[int] = []
    invalid_rows: list[str] = []
    for line_number, line in enumerate(read_text(path).splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            invalid_json.append(line_number)
            continue
        if not isinstance(item, dict):
            invalid_json.append(line_number)
            continue
        entries.append(item)
        entry_id = str(item.get("entry_id") or "").strip()
        issue_id = str(item.get("issue_id") or "").strip()
        gate = str(item.get("gate") or "").strip()
        disposition = str(item.get("disposition") or "").strip()
        evidence = item.get("evidence")
        recheck = str(item.get("recheck") or "").strip()
        if not (
            entry_id
            and issue_id
            and gate in GATES
            and disposition in VALID_DISPOSITIONS
            and _has_nonempty_values(evidence)
            and recheck
        ):
            invalid_rows.append(entry_id or f"line:{line_number}")

    entry_ids = [str(item.get("entry_id") or "") for item in entries if isinstance(item, dict)]
    duplicates = sorted({item for item in entry_ids if item and entry_ids.count(item) > 1})
    checks = [
        _row("repair ledger exists", True, path=str(path)),
        _row("repair ledger contains valid JSON objects", not invalid_json, detail=invalid_json),
        _row("repair ledger rows contain complete resolution fields", not invalid_rows, detail=invalid_rows[:40]),
        _row("repair ledger entry ids are unique", not duplicates, detail=duplicates),
    ]
    return entries, checks


def ledger_checks(root: Path) -> list[dict[str, Any]]:
    return _load_ledger(root)[1]


def gate_verdict_checks(root: Path, gate: str, *, require_pass: bool = True) -> list[dict[str, Any]]:
    path = root / "audit" / "verdicts" / f"{gate}.json"
    data = load_json(path)
    if not isinstance(data, dict):
        return [_row(f"{gate} verdict exists and is readable", False, path=str(path))]

    checks: list[dict[str, Any]] = [
        _row(f"{gate} verdict exists and is readable", True, path=str(path))
    ]
    schema_problems: list[str] = []
    if data.get("schema_version") != 1:
        schema_problems.append("schema_version")
    if data.get("gate") != gate:
        schema_problems.append("gate")
    if data.get("domain") != GATE_DOMAINS[gate]:
        schema_problems.append("domain")
    round_value = data.get("round")
    if not isinstance(round_value, int) or isinstance(round_value, bool) or round_value < 1:
        schema_problems.append("round")
    mode = str(data.get("mode") or "")
    if mode not in {"full", "incremental"}:
        schema_problems.append("mode")
    if mode == "incremental":
        previous_round = data.get("previous_round")
        if (
            not isinstance(previous_round, int)
            or isinstance(previous_round, bool)
            or previous_round < 1
            or (isinstance(round_value, int) and previous_round >= round_value)
        ):
            schema_problems.append("previous_round")
    status = str(data.get("status") or "")
    if status not in VALID_STATUSES:
        schema_problems.append("status")
    scope = data.get("scope")
    if not isinstance(scope, list) or not scope:
        schema_problems.append("scope")
    checks.append(
        _row(
            f"{gate} verdict has a valid schema and round contract",
            not schema_problems,
            detail=schema_problems,
        )
    )

    input_rows = data.get("inputs")
    inputs = input_rows if isinstance(input_rows, list) else []
    present_inputs: set[str] = set()
    missing_inputs: list[str] = []
    hash_mismatches: list[str] = []
    for item in inputs:
        if not isinstance(item, dict):
            continue
        file_path, relative = _relative_file(root, item.get("path"))
        if file_path is None or not file_path.is_file():
            missing_inputs.append(str(item.get("path") or ""))
            continue
        present_inputs.add(relative)
        expected_hash = str(item.get("sha256") or "").strip().lower()
        actual_hash = sha256_file(file_path)
        if not expected_hash or expected_hash != actual_hash:
            hash_mismatches.append(relative)
    required_inputs = set(REQUIRED_GATE_INPUTS[gate])
    missing_required = sorted(required_inputs - present_inputs)
    checks.append(
        _row(
            f"{gate} verdict binds relative input artifacts",
            bool(inputs) and not missing_inputs,
            detail=missing_inputs,
        )
    )
    checks.append(
        _row(
            f"{gate} verdict input hashes match current artifacts",
            not hash_mismatches,
            detail=hash_mismatches,
        )
    )
    checks.append(
        _row(
            f"{gate} verdict covers its required artifacts",
            not missing_required,
            detail=missing_required,
        )
    )

    review_rows = data.get("checks")
    reviews = review_rows if isinstance(review_rows, list) else []
    review_problems: list[str] = []
    for index, item in enumerate(reviews):
        if not isinstance(item, dict):
            review_problems.append(f"checks[{index}]")
            continue
        item_id = str(item.get("id") or "").strip()
        item_status = str(item.get("status") or "").strip()
        evidence = item.get("evidence")
        if not item_id or item_status not in VALID_CHECK_STATUSES:
            review_problems.append(f"checks[{index}]")
        if not _has_nonempty_values(evidence):
            review_problems.append(f"{item_id or index}:evidence")
    checks.append(
        _row(
            f"{gate} verdict records check evidence",
            bool(reviews) and not review_problems,
            detail=review_problems[:40],
        )
    )

    issue_rows = data.get("issues")
    issues = issue_rows if isinstance(issue_rows, list) else []
    issue_problems: list[str] = []
    blocking_unresolved: list[str] = []
    for index, issue in enumerate(issues):
        if not isinstance(issue, dict):
            issue_problems.append(f"issues[{index}]")
            continue
        issue_id = str(issue.get("id") or "").strip()
        severity = str(issue.get("severity") or "").strip()
        finding = str(issue.get("finding") or "").strip()
        evidence = issue.get("evidence")
        recheck = str(issue.get("recheck") or "").strip()
        disposition = str(issue.get("disposition") or "").strip()
        if not issue_id or not finding or not recheck or not _has_nonempty_values(evidence):
            issue_problems.append(issue_id or f"issues[{index}]")
        if severity == "blocking":
            if disposition in RESOLVED_DISPOSITIONS:
                resolution = issue.get("resolution")
                if (
                    not isinstance(resolution, dict)
                    or not str(resolution.get("entry_id") or "").strip()
                    or not _has_nonempty_values(resolution.get("evidence"))
                ):
                    issue_problems.append(f"{issue_id}:resolution")
            elif disposition == "deferred" and issue.get("user_accepted") is True and issue.get("blocks_delivery") is False:
                pass
            else:
                blocking_unresolved.append(issue_id or f"issues[{index}]")
        elif disposition and disposition not in VALID_DISPOSITIONS:
            issue_problems.append(f"{issue_id}:disposition")
    checks.append(
        _row(
            f"{gate} verdict issues record evidence and disposition",
            not issue_problems,
            detail=issue_problems[:40],
        )
    )

    failed_reviews = [
        str(item.get("id") or "check")
        for item in reviews
        if isinstance(item, dict) and item.get("status") in {"fail", "blocked"}
    ]
    status_problems: list[str] = []
    if status == "pass" and (blocking_unresolved or failed_reviews):
        status_problems.append("pass-with-unresolved-blocking-items")
    if status == "fail" and not (blocking_unresolved or failed_reviews):
        status_problems.append("fail-without-blocking-evidence")
    if status == "blocked" and not str(data.get("blocked_reason") or "").strip():
        status_problems.append("missing-blocked-reason")
    if status == "not_applicable" and not (
        str(data.get("not_applicable_reason") or "").strip() and str(data.get("authority") or "").strip()
    ):
        status_problems.append("missing-not-applicable-authority")
    checks.append(
        _row(
            f"{gate} verdict status agrees with its findings",
            not status_problems,
            detail=status_problems,
        )
    )
    if require_pass:
        contract_problems = (
            schema_problems
            + missing_inputs
            + hash_mismatches
            + missing_required
            + review_problems
            + issue_problems
            + status_problems
        )
        checks.append(
            _row(
                f"{gate} verdict passed",
                status == "pass" and not contract_problems,
                detail={
                    "status": status,
                    "unresolved": blocking_unresolved,
                    "failed_checks": failed_reviews,
                    "contract_problems": contract_problems,
                },
            )
        )
    return checks


def repair_resolution_checks(root: Path) -> list[dict[str, Any]]:
    ledger, _ = _load_ledger(root)
    rows = [item for item in ledger if isinstance(item, dict)]
    by_entry = {str(item.get("entry_id") or ""): item for item in rows if item.get("entry_id")}
    missing: list[str] = []
    for gate in GATES:
        data = load_json(root / "audit" / "verdicts" / f"{gate}.json")
        if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
            continue
        for issue in data["issues"]:
            if not isinstance(issue, dict) or issue.get("severity") != "blocking":
                continue
            issue_id = str(issue.get("id") or "").strip()
            disposition = str(issue.get("disposition") or "").strip()
            if disposition in RESOLVED_DISPOSITIONS or disposition == "deferred":
                matching_rows: list[dict[str, Any]] = []
                if disposition in RESOLVED_DISPOSITIONS:
                    resolution = issue.get("resolution")
                    resolution = resolution if isinstance(resolution, dict) else {}
                    entry_id = str(resolution.get("entry_id") or "").strip()
                    row = by_entry.get(entry_id)
                    if row:
                        matching_rows.append(row)
                else:
                    matching_rows = rows
                matched = any(
                    str(row.get("gate") or "") == gate
                    and str(row.get("issue_id") or "") == issue_id
                    and str(row.get("disposition") or "") == disposition
                    for row in matching_rows
                )
                if not matched:
                    missing.append(f"{gate}:{issue_id}:{disposition}")
    return [
        _row(
            "blocking issue resolutions match the repair ledger",
            not missing,
            detail=missing[:40] if missing else "all recorded resolutions have ledger evidence",
        )
    ]


def validate_workspace(root: Path, gate: str = "all") -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    profile = gate_profile(root)
    if gate == "all":
        if profile == "integrated":
            checks.extend(preflight_checks(root))
        checks.extend(claim_trace_checks(root))
        checks.extend(ledger_checks(root))
        for item in GATES:
            checks.extend(gate_verdict_checks(root, item, require_pass=True))
        checks.extend(repair_resolution_checks(root))
    else:
        checks.extend(gate_verdict_checks(root, gate, require_pass=True))
        checks.extend(ledger_checks(root))
        checks.extend(repair_resolution_checks(root))
    failed = [check for check in checks if not check.get("passed")]
    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "root": str(root),
        "gate": gate,
        "passed": not failed,
        "summary": {"checks": len(checks), "passed": len(checks) - len(failed), "failed": len(failed)},
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--gate", choices=["all", *GATES], default="all")
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    report = validate_workspace(root, args.gate)
    if not args.no_write:
        write_json_atomic(root / "audit" / "GATE_CHECK.json", report)
    print(
        f"gate_check[{args.gate}]: {'PASS' if report['passed'] else 'FAIL'} "
        f"({report['summary']['passed']} passed, {report['summary']['failed']} failed / "
        f"{report['summary']['checks']} checks)"
    )
    for check in report["checks"]:
        if not check.get("passed"):
            print(f"  FAIL {check['name']}: {check.get('detail') or check.get('path') or ''}")
    if not args.no_write:
        print(f"  report: {root / 'audit' / 'GATE_CHECK.json'}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
