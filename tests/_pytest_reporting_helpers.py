"""Pytest reporting helpers for repository tests."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import time
from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.env import get_env
from tests._allure import attach_json
from tests._allure import attach_text
from tests._pytest_selection_helpers import _get_item_metadata
from tests._pytest_selection_helpers import _init_label_audit
from tests._reporting import REPORT_OUTCOMES

# ============================================================================
# Test Data
# ============================================================================

ROOT = Path(__file__).resolve().parents[1]
_REPORT_ENV = "DI_EFFECT_TEST_REPORT"
_REPORT_DIR_ENV = "DI_EFFECT_TEST_REPORT_DIR"
_REPORT_NAME_ENV = "DI_EFFECT_TEST_REPORT_NAME"
_ALLURE_RESULTS_ENV = "DI_EFFECT_ALLURE_RESULTS_DIR"
_ALLURE_REPORT_ENV = "DI_EFFECT_ALLURE_REPORT_DIR"
_JUNIT_XML_ENV = "DI_EFFECT_JUNIT_XML"
_COVERAGE_XML_ENV = "DI_EFFECT_COVERAGE_XML"
_COVERAGE_JSON_ENV = "DI_EFFECT_COVERAGE_JSON"
_OUTCOME_PRIORITY = {
    "passed": 0,
    "xfailed": 1,
    "skipped": 2,
    "xpassed": 3,
    "failed": 4,
    "error": 5,
}
_ATTACHMENT_LIMIT = 20000

# ============================================================================
# Private Helpers
# ============================================================================


def _report_enabled() -> bool:
    """Return whether structured pytest reporting is enabled for the current run."""
    if get_env(_REPORT_ENV, default="").strip().lower() not in ("", "0", "false", "no", "off"):
        return True
    return bool(get_env(_REPORT_DIR_ENV, default=None) or get_env(_REPORT_NAME_ENV, default=None))


def _format_timestamp(ts: float) -> str:
    """Format one Unix timestamp in canonical UTC ISO-8601 form."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


def _normalize_report_name(raw: str | None) -> str:
    """Normalize one report basename override into the canonical artifact-safe token."""
    if not raw:
        return "summary"
    name = raw.strip()
    if not name:
        return "summary"
    if name.endswith((".json", ".md")):
        name = Path(name).stem
    name = name.replace("\\", "_").replace("/", "_")
    return name or "summary"


def _resolve_report_dir() -> Path:
    """Resolve the canonical directory used for structured pytest report artifacts."""
    raw = get_env(_REPORT_DIR_ENV, default=None)
    if raw:
        report_dir = Path(raw)
        if not report_dir.is_absolute():
            report_dir = ROOT / report_dir
        return report_dir
    return ROOT / "build" / "runtime" / "work" / "pytest" / "reports"


def _collect_git_info() -> dict[str, str]:
    """Collect the current Git branch, commit, and dirty-state summary."""
    info: dict[str, str] = {}
    branch = _git_stdout("rev-parse", "--abbrev-ref", "HEAD")
    if branch:
        info["branch"] = branch
    commit = _git_stdout("rev-parse", "--short", "HEAD")
    if commit:
        info["commit"] = commit
    status = _git_stdout("status", "--porcelain")
    if status is not None:
        info["dirty"] = "true" if status else "false"
    return info


def _git_stdout(*args: str) -> str | None:
    """Return the stripped output of one read-only Git query, or ``None`` when it fails."""
    completed = subprocess.run(
        ["git", "--no-optional-locks", *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def _empty_outcomes() -> dict[str, int]:
    """Return one zeroed outcome-count mapping for canonical pytest outcomes."""
    return dict.fromkeys(REPORT_OUTCOMES, 0)


def _bump_outcome(counts: dict[str, int], outcome: str) -> None:
    """Increment one outcome bucket on the running count mapping."""
    if outcome not in counts:
        counts[outcome] = 0
    counts[outcome] += 1


def _resolve_report_state(config: object) -> dict[str, object] | None:
    """Resolve the structured-report state payload attached to the active pytest config."""
    if not _report_enabled():
        return None
    state = getattr(config, "_di_effect_report", None)
    if state is None:
        report_dir = _resolve_report_dir()
        report_name = _normalize_report_name(get_env(_REPORT_NAME_ENV, default=None))
        state = {
            "schema_version": 1,
            "status": None,
            "exit_code": None,
            "run": {},
            "collection": {"selected": 0, "deselected": 0, "total": 0},
            "outcomes": _empty_outcomes(),
            "by_layer": {},
            "by_component": {},
            "by_module": {},
            "label_audit": _init_label_audit(),
            "warnings": {"count": 0, "by_category": {}},
            "artifacts": {},
            "slow_tests": [],
            "_report_base": report_dir / report_name,
            "_node_meta": {},
            "_node_outcomes": {},
            "_worker_reports": [],
            "_start_ts": None,
            "_written": False,
        }
        config._di_effect_report = state
    return state


def _truncate_attachment(text: str | None, limit: int = _ATTACHMENT_LIMIT) -> str | None:
    """Return one attachment payload truncated to the configured size budget."""
    if not text:
        return None
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]"


def _attach_failure_artifacts(item: object, report: object) -> None:
    """Attach failure metadata and captured output to the active Allure report."""
    meta = _get_item_metadata(item)
    attach_json("metadata", meta)

    longrepr = getattr(report, "longreprtext", None)
    if longrepr is None:
        longrepr = str(getattr(report, "longrepr", "") or "")
    longrepr = _truncate_attachment(longrepr)
    if longrepr:
        attach_text("traceback", longrepr)

    stdout = _truncate_attachment(getattr(report, "capstdout", None))
    if stdout:
        attach_text("stdout", stdout)

    stderr = _truncate_attachment(getattr(report, "capstderr", None))
    if stderr:
        attach_text("stderr", stderr)

    caplog = _truncate_attachment(getattr(report, "caplog", None))
    if caplog:
        attach_text("log", caplog)


def _report_outcome_for(report: object) -> str:
    """Return the canonical public outcome label for one pytest phase report."""
    wasxfail = getattr(report, "wasxfail", False)
    if wasxfail:
        if report.outcome == "passed":
            return "xpassed"
        return "xfailed"
    return report.outcome


def _choose_outcome(current: str | None, candidate: str) -> str:
    """Return the higher-priority public outcome between the current and candidate values."""
    if current is None:
        return candidate
    return (
        candidate
        if _OUTCOME_PRIORITY.get(candidate, 0) >= _OUTCOME_PRIORITY.get(current, 0)
        else current
    )


def _count_or_zero(value: object) -> int:
    """Normalize one potentially-empty counter payload to an integer."""
    try:
        return int(value or 0)
    except TypeError, ValueError:
        return 0


def _merge_outcome_counts(target: dict[str, int], source: dict[str, object]) -> None:
    """Merge one outcome-count mapping into the running total."""
    for outcome in REPORT_OUTCOMES:
        target[outcome] = _count_or_zero(target.get(outcome)) + _count_or_zero(source.get(outcome))


def _merge_group_outcomes(
    target: dict[str, dict[str, int]],
    source: dict[str, object],
) -> None:
    """Merge grouped outcome counts into the running total."""
    for group, raw_counts in source.items():
        name = str(group or "").strip()
        if not name or not isinstance(raw_counts, dict):
            continue
        group_counts = target.setdefault(name, _empty_outcomes())
        _merge_outcome_counts(group_counts, raw_counts)


def _normalize_collection_payload(payload: dict[str, object]) -> dict[str, int]:
    """Return one normalized public collection payload."""
    return {
        "selected": _count_or_zero(payload.get("selected")),
        "deselected": _count_or_zero(payload.get("deselected")),
        "total": _count_or_zero(payload.get("total")),
    }


def _normalize_label_audit_payload(payload: dict[str, object]) -> dict[str, object]:
    """Return one normalized public label-audit payload."""
    return {
        "total": _count_or_zero(payload.get("total")),
        "missing_layer": _count_or_zero(payload.get("missing_layer")),
        "missing_component": _count_or_zero(payload.get("missing_component")),
        "missing_module": _count_or_zero(payload.get("missing_module")),
        "missing_layer_samples": list(payload.get("missing_layer_samples", [])),
        "missing_component_samples": list(payload.get("missing_component_samples", [])),
        "missing_module_samples": list(payload.get("missing_module_samples", [])),
    }


def _count_terminal_stat_items(stats: Mapping[str, object], key: str) -> int:
    """Return the number of terminal-reporter items for one pytest stat key."""
    value = stats.get(key)
    if isinstance(value, (list, tuple, set)):
        return len(value)
    return _count_or_zero(value)


def _terminal_outcome_counts(stats: Mapping[str, object]) -> dict[str, int]:
    """Return outcome counts from pytest terminal reporter stats."""
    return {outcome: _count_terminal_stat_items(stats, outcome) for outcome in REPORT_OUTCOMES}


def _terminal_collection_payload(stats: Mapping[str, object]) -> dict[str, int]:
    """Return collection counts from pytest terminal reporter stats."""
    outcomes = _terminal_outcome_counts(stats)
    selected = sum(outcomes.values())
    deselected = _count_terminal_stat_items(stats, "deselected")
    return {
        "selected": selected,
        "deselected": deselected,
        "total": selected + deselected,
    }


def _has_terminal_collection_payload(payload: Mapping[str, int]) -> bool:
    """Return whether terminal stats contain public collection information."""
    return bool(payload.get("selected") or payload.get("deselected") or payload.get("total"))


def _merge_worker_report_payloads(
    state: dict[str, object],
    *,
    outcomes: dict[str, int],
    by_layer: dict[str, dict[str, int]],
    by_component: dict[str, dict[str, int]],
    by_module: dict[str, dict[str, int]],
    slow_tests: list[dict[str, object]],
) -> None:
    """Merge finalized worker payloads collected from xdist workers."""
    worker_reports = state.get("_worker_reports", [])
    if not isinstance(worker_reports, list):
        return

    collection = state.get("collection", {})
    label_audit = state.get("label_audit", {})
    for payload in worker_reports:
        if not isinstance(payload, dict):
            continue
        worker_collection = payload.get("collection", {})
        if (
            isinstance(worker_collection, dict)
            and _count_or_zero(collection.get("total")) == 0
            and _count_or_zero(worker_collection.get("total")) > 0
        ):
            state["collection"] = _normalize_collection_payload(worker_collection)
            collection = state["collection"]

        worker_label_audit = payload.get("label_audit", {})
        if (
            isinstance(worker_label_audit, dict)
            and _count_or_zero(label_audit.get("total")) == 0
            and _count_or_zero(worker_label_audit.get("total")) > 0
        ):
            state["label_audit"] = _normalize_label_audit_payload(worker_label_audit)
            label_audit = state["label_audit"]

        worker_outcomes = payload.get("outcomes", {})
        if isinstance(worker_outcomes, dict):
            _merge_outcome_counts(outcomes, worker_outcomes)

        worker_by_layer = payload.get("by_layer", {})
        if isinstance(worker_by_layer, dict):
            _merge_group_outcomes(by_layer, worker_by_layer)

        worker_by_component = payload.get("by_component", {})
        if isinstance(worker_by_component, dict):
            _merge_group_outcomes(by_component, worker_by_component)

        worker_by_module = payload.get("by_module", {})
        if isinstance(worker_by_module, dict):
            _merge_group_outcomes(by_module, worker_by_module)

        for item in payload.get("slow_tests", []):
            if not isinstance(item, dict):
                continue
            try:
                duration = round(float(item.get("duration_s")), 3)
            except TypeError, ValueError:
                continue
            slow_tests.append(
                {
                    "nodeid": str(item.get("nodeid") or ""),
                    "duration_s": duration,
                    "layer": item.get("layer"),
                    "component": item.get("component"),
                    "module": item.get("module"),
                }
            )


def _finalize_report(
    state: dict[str, object],
    exitstatus: int,
    *,
    terminal_stats: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build the final public pytest report payload from in-memory session state."""
    run = state.get("run", {})
    start_ts = state.get("_start_ts")
    end_ts = time.time()
    if start_ts is None:
        start_ts = end_ts
    run["end"] = _format_timestamp(end_ts)
    run["duration_s"] = round(end_ts - start_ts, 3)
    state["run"] = run

    exit_code = int(exitstatus)
    state["exit_code"] = exit_code
    status_map = {
        0: "passed",
        1: "failed",
        2: "interrupted",
        3: "error",
        4: "usage_error",
        5: "no_tests",
    }
    state["status"] = status_map.get(exit_code, "error")

    node_meta: dict[str, dict[str, str | None]] = state.get("_node_meta", {})
    node_outcomes: dict[str, dict[str, object]] = state.get("_node_outcomes", {})

    outcomes = _empty_outcomes()
    by_layer: dict[str, dict[str, int]] = {}
    by_component: dict[str, dict[str, int]] = {}
    by_module: dict[str, dict[str, int]] = {}
    slow_tests = []

    for nodeid, data in node_outcomes.items():
        outcome = data.get("outcome")
        if not outcome:
            continue
        _bump_outcome(outcomes, outcome)
        meta = node_meta.get(nodeid, {})
        layer = meta.get("layer") or "unclassified"
        component = meta.get("component") or "root"
        module = meta.get("module") or "unknown"

        layer_counts = by_layer.setdefault(layer, _empty_outcomes())
        component_counts = by_component.setdefault(component, _empty_outcomes())
        module_counts = by_module.setdefault(module, _empty_outcomes())
        _bump_outcome(layer_counts, outcome)
        _bump_outcome(component_counts, outcome)
        _bump_outcome(module_counts, outcome)

        duration = data.get("duration_s")
        if duration is not None:
            slow_tests.append(
                {
                    "nodeid": nodeid,
                    "duration_s": round(float(duration), 3),
                    "layer": meta.get("layer"),
                    "component": meta.get("component"),
                    "module": meta.get("module"),
                }
            )

    _merge_worker_report_payloads(
        state,
        outcomes=outcomes,
        by_layer=by_layer,
        by_component=by_component,
        by_module=by_module,
        slow_tests=slow_tests,
    )

    slow_tests.sort(key=lambda item: item["duration_s"], reverse=True)

    if terminal_stats is not None:
        terminal_collection = _terminal_collection_payload(terminal_stats)
        if _has_terminal_collection_payload(terminal_collection):
            state["collection"] = terminal_collection
            outcomes = _terminal_outcome_counts(terminal_stats)

    state["outcomes"] = outcomes
    state["by_layer"] = by_layer
    state["by_component"] = by_component
    state["by_module"] = by_module
    state["slow_tests"] = slow_tests[:10]

    return {key: value for key, value in state.items() if not key.startswith("_")}


def _resolve_run_targets(config: object) -> list[str]:
    """Return normalized positional pytest targets for the current session."""
    raw_targets = getattr(config, "args", None)
    if not raw_targets:
        invocation = getattr(config, "invocation_params", None)
        raw_targets = getattr(invocation, "args", None) if invocation is not None else None
    targets: list[str] = []
    for value in raw_targets or []:
        text = str(value).strip()
        if text and text not in targets:
            targets.append(text)
    return targets


def _is_xdist_worker(config: object) -> bool:
    """Return whether the current pytest process is one xdist worker."""
    return getattr(config, "workerinput", None) is not None
