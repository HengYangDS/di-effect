"""Dataset contract validation and the derived fact mode.

Responsibility: Validate one merged DatasetContract and derive its fact mode from fact_kind and
temporal_shape.
Usage: Use when a dataset contract must be checked before claims or a compare read it.
Boundary: Contract schema validation only; no storage, catalog or execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from datetime import timedelta
from decimal import Decimal
from decimal import InvalidOperation

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report
from di_effect_data.cdc.late_policy import LATE_POLICIES
from di_effect_data.contract.arbitration import rule_known_from
from di_effect_data.domain.source import SOURCE_KINDS

# ============================================================================
# Types and Constants
# ============================================================================

DATASET_CONTRACT_SCHEMA = "di-effect.dataset-contract.v1"
FACT_KINDS = ("event", "state", "attribute")
TEMPORAL_SHAPES = ("point", "interval")
READ_MODES = ("final", "provisional", "as_of", "pinned", "audit")
CONTENT_TYPES = ("append", "overwrite", "delete", "ignore")
BINDING_SCOPES = ("version", "key")
COMPARATORS = ("exact", "decimal")
MUTATIONS = ("append", "physical_update_delete")
MIN_APPROVAL_ROLES = 2
NULL_SEMANTICS = ("equal", "mismatch")
LAG_WINDOW_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
_LAG_WINDOW_RE = re.compile(r"^\s*(\d+)\s*([smhdw])\s*$")
REQUIRED_SECTIONS = (
    "id",
    "version",
    "fact_kind",
    "temporal_shape",
    "logical_key",
    "sources",
    "read_modes",
    "arbitration",
    "comparison",
    "coverage",
    "completeness",
    "revision",
    "window",
    "gate",
    "quality",
    "retention",
    "evidence",
)

# ============================================================================
# Public API
# ============================================================================


def parse_lag_window(value: object) -> timedelta | None:
    """Parse a lag window duration such as 1d, 2h or 30m; return None when unreadable."""
    if not isinstance(value, str):
        return None
    match = _LAG_WINDOW_RE.match(value)
    if not match:
        return None
    amount = int(match.group(1))
    if amount <= 0:
        return None
    try:
        return timedelta(seconds=amount * LAG_WINDOW_UNITS[match.group(2)])
    except OverflowError:
        return None


def contract_mode(contract: Mapping[str, object]) -> str:
    """Derive the fact mode from fact_kind and temporal_shape."""
    fact_kind = contract.get("fact_kind")
    shape = contract.get("temporal_shape")
    if fact_kind == "event":
        return "append"
    if fact_kind == "state" and shape == "point":
        return "document" if contract.get("payload_kind") == "object_ref" else "revision"
    if fact_kind == "attribute" and shape == "interval":
        return "interval"
    raise ValueError(f"unsupported fact_kind and temporal_shape: {fact_kind!r}, {shape!r}")


def validate_dataset_contract(contract: Mapping[str, object]) -> ValidationReport:
    """Validate one merged dataset contract and return its report."""
    issues: list[ValidationIssue] = [
        issue(
            f"dataset contract missing section: {section}", code="missing_section", path=(section,)
        )
        for section in REQUIRED_SECTIONS
        if section not in contract
    ]
    issues.extend(_identity_issues(contract))
    issues.extend(_shape_issues(contract))
    issues.extend(_source_issues(contract))
    issues.extend(_read_mode_issues(contract))
    issues.extend(_mutation_issues(contract))
    issues.extend(_arbitration_issues(contract))
    issues.extend(_comparison_issues(contract))
    issues.extend(_revision_issues(contract))
    issues.extend(_window_issues(contract))
    issues.extend(_gate_issues(contract))
    issues.extend(_section_issues(contract, "coverage", ("rules", "version")))
    issues.extend(_section_issues(contract, "completeness", ("fill",)))
    issues.extend(_section_issues(contract, "quality", ("checks",)))
    issues.extend(_section_issues(contract, "retention", ()))
    issues.extend(_section_issues(contract, "evidence", ()))
    return report(*issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _identity_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    return [
        issue(f"{name} must be non-empty text", code="invalid_value", path=(name,))
        for name in ("id", "version")
        if name in contract and not _text(contract.get(name))
    ]


def _shape_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    fact_kind = contract.get("fact_kind")
    if fact_kind not in FACT_KINDS:
        issues.append(
            issue(f"unknown fact_kind: {fact_kind!r}", code="unknown_value", path=("fact_kind",))
        )
    shape = contract.get("temporal_shape")
    if shape not in TEMPORAL_SHAPES:
        issues.append(
            issue(
                f"unknown temporal_shape: {shape!r}", code="unknown_value", path=("temporal_shape",)
            )
        )
    logical_key = contract.get("logical_key")
    if not isinstance(logical_key, (list, tuple)) or not logical_key:
        issues.append(
            issue(
                "logical_key must be a non-empty list", code="invalid_value", path=("logical_key",)
            )
        )
    try:
        contract_mode(contract)
    except ValueError as exc:
        issues.append(issue(str(exc), code="unsupported_mode", path=("fact_kind",)))
    return issues


def _source_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    sources = contract.get("sources")
    if not isinstance(sources, (list, tuple)) or not sources:
        return [issue("sources must be a non-empty list", code="invalid_value", path=("sources",))]
    issues: list[ValidationIssue] = []
    seen: set[str] = set()
    for index, source in enumerate(sources):
        path = ("sources", str(index))
        if not isinstance(source, Mapping):
            issues.append(issue("a source must be a mapping", code="invalid_value", path=path))
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            issues.append(
                issue("source id must be non-empty text", code="invalid_value", path=path)
            )
        elif source_id in seen:
            issues.append(issue(f"duplicate source id: {source_id}", code="duplicate", path=path))
        else:
            seen.add(source_id)
        if source.get("kind") not in SOURCE_KINDS:
            issues.append(
                issue(
                    f"unknown source kind: {source.get('kind')!r}", code="unknown_value", path=path
                )
            )
        if not _text(source.get("licence_version")):
            issues.append(
                issue(
                    "source licence_version must be non-empty text", code="invalid_value", path=path
                )
            )
    return issues


def _read_mode_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    modes = contract.get("read_modes")
    if not isinstance(modes, (list, tuple)) or not modes:
        return [
            issue("read_modes must be a non-empty list", code="invalid_value", path=("read_modes",))
        ]
    issues: list[ValidationIssue] = []
    seen: set[str] = set()
    for index, entry in enumerate(modes):
        path = ("read_modes", str(index))
        if not isinstance(entry, Mapping):
            issues.append(issue("a read mode must be a mapping", code="invalid_value", path=path))
            continue
        mode = entry.get("mode")
        if mode not in READ_MODES:
            issues.append(issue(f"unknown read mode: {mode!r}", code="unknown_value", path=path))
        elif mode in seen:
            issues.append(issue(f"duplicate read mode: {mode}", code="duplicate", path=path))
        else:
            seen.add(mode)
        if not _text(entry.get("authorization")):
            issues.append(
                issue(
                    "read mode authorization must be non-empty text",
                    code="invalid_value",
                    path=path,
                )
            )
        if not _text(entry.get("audit")):
            issues.append(
                issue("read mode audit must be non-empty text", code="invalid_value", path=path)
            )
    if contract.get("fact_kind") == "event" and not _has_row_level_as_of(modes):
        issues.append(
            issue(
                "an event contract needs a row-level as_of read mode",
                code="missing_row_level_as_of",
                path=("read_modes",),
            )
        )
    return issues


def _mutation_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    mutation = contract.get("mutation", "append")
    if mutation not in MUTATIONS:
        return [issue(f"unknown mutation: {mutation!r}", code="unknown_value", path=("mutation",))]
    if mutation != "physical_update_delete":
        return []
    if contract.get("derived") is not True:
        return [
            issue(
                "a table written by physical UPDATE or DELETE needs a derived table declaration",
                code="row_level_as_of_requires_immutable_append",
                path=("mutation",),
            )
        ]
    issues: list[ValidationIssue] = []
    modes = contract.get("read_modes")
    if isinstance(modes, (list, tuple)) and _has_row_level_as_of(modes):
        issues.append(
            issue(
                "a derived table bounded by the reproducibility horizon has no row-level as_of",
                code="derived_row_level_as_of_refused",
                path=("read_modes",),
            )
        )
    retention = contract.get("retention")
    if not isinstance(retention, Mapping) or not _text(retention.get("reproducibility_horizon")):
        issues.append(
            issue(
                "a derived table needs a reproducibility_horizon in retention",
                code="missing_reproducibility_horizon",
                path=("retention",),
            )
        )
    return issues


def _arbitration_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    rules = contract.get("arbitration")
    if not isinstance(rules, (list, tuple)) or not rules:
        return [
            issue(
                "arbitration must be a non-empty list", code="invalid_value", path=("arbitration",)
            )
        ]
    issues: list[ValidationIssue] = []
    for index, rule in enumerate(rules):
        path = ("arbitration", str(index))
        if not isinstance(rule, Mapping):
            issues.append(
                issue("an arbitration rule must be a mapping", code="invalid_value", path=path)
            )
            continue
        issues.extend(
            issue(f"arbitration {key} must be non-empty text", code="invalid_value", path=path)
            for key in ("rule_version", "tie_break", "evidence_level")
            if not _text(rule.get(key))
        )
        candidates = rule.get("candidates")
        if not isinstance(candidates, (list, tuple)) or not candidates:
            issues.append(
                issue(
                    "arbitration candidates must be a non-empty list",
                    code="invalid_value",
                    path=path,
                )
            )
    issues.extend(_rule_order_issues([rule for rule in rules if isinstance(rule, Mapping)]))
    return issues


def _rule_order_issues(rules: list[Mapping[str, object]]) -> list[ValidationIssue]:
    """Report rules whose known_from is unreadable or that share a known_from or version."""
    messages: list[str] = []
    stamps: set[object] = set()
    versions: set[str] = set()
    for rule in rules:
        version = str(rule.get("rule_version"))
        if version in versions:
            messages.append(f"arbitration rule_version is repeated: {version!r}")
        versions.add(version)
        try:
            stamp = rule_known_from(rule)
        except ValueError as exc:
            messages.append(str(exc))
            continue
        if stamp in stamps:
            messages.append(f"arbitration rule {version!r} shares its known_from with another")
        stamps.add(stamp)
    return [issue(message, code="invalid_value", path=("arbitration",)) for message in messages]


def _comparison_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    comparison = contract.get("comparison")
    if not isinstance(comparison, Mapping):
        return [issue("comparison must be a mapping", code="invalid_value", path=("comparison",))]
    fields = comparison.get("fields")
    if not isinstance(fields, (list, tuple)) or not fields:
        return [
            issue(
                "comparison fields must be a non-empty list",
                code="invalid_value",
                path=("comparison", "fields"),
            )
        ]
    issues: list[ValidationIssue] = []
    for index, field in enumerate(fields):
        path = ("comparison", "fields", str(index))
        if not isinstance(field, Mapping):
            issues.append(
                issue("a comparison field must be a mapping", code="invalid_value", path=path)
            )
            continue
        if not _text(field.get("name")):
            issues.append(
                issue(
                    "comparison field name must be non-empty text", code="invalid_value", path=path
                )
            )
        if field.get("comparator") not in COMPARATORS:
            issues.append(
                issue(
                    f"unknown comparator: {field.get('comparator')!r}",
                    code="unknown_value",
                    path=path,
                )
            )
        if field.get("null_semantics") not in NULL_SEMANTICS:
            issues.append(
                issue(
                    f"unknown null_semantics: {field.get('null_semantics')!r}",
                    code="unknown_value",
                    path=path,
                )
            )
        issues.extend(_decimal_field_issues(field, path))
    return issues


def _decimal_field_issues(
    field: Mapping[str, object], path: tuple[str, ...]
) -> list[ValidationIssue]:
    if field.get("comparator") != "decimal":
        return []
    issues: list[ValidationIssue] = []
    threshold = field.get("threshold")
    if not _valid_threshold(threshold):
        issues.append(
            issue(
                "a decimal comparator needs a finite non-negative threshold",
                code="invalid_value",
                path=path,
            )
        )
    precision = field.get("precision")
    if not isinstance(precision, int) or isinstance(precision, bool) or precision < 0:
        issues.append(
            issue(
                "a decimal comparator needs a non-negative integer precision",
                code="invalid_value",
                path=path,
            )
        )
    return issues


def _revision_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    revision = contract.get("revision")
    if not isinstance(revision, Mapping):
        return [issue("revision must be a mapping", code="invalid_value", path=("revision",))]
    issues: list[ValidationIssue] = []
    allowed = revision.get("allowed_content_types")
    if not isinstance(allowed, (list, tuple)) or not allowed:
        issues.append(
            issue(
                "revision allowed_content_types must be a non-empty list",
                code="invalid_value",
                path=("revision",),
            )
        )
    else:
        issues.extend(
            issue(f"unknown content type: {item!r}", code="unknown_value", path=("revision",))
            for item in allowed
            if item not in CONTENT_TYPES
        )
    roles = revision.get("approval_roles")
    role_list = list(roles) if isinstance(roles, (list, tuple)) else []
    named = [role for role in role_list if _text(role)]
    if len(set(named)) < MIN_APPROVAL_ROLES or len(named) != len(role_list):
        issues.append(
            issue(
                "revision approval_roles needs two distinct non-empty roles",
                code="invalid_value",
                path=("revision",),
            )
        )
    scopes = revision.get("binding_scopes")
    if (
        not isinstance(scopes, (list, tuple))
        or not scopes
        or any(scope not in BINDING_SCOPES for scope in scopes)
    ):
        issues.append(
            issue(
                "revision binding_scopes must name version or key",
                code="invalid_value",
                path=("revision",),
            )
        )
    if not isinstance(revision.get("expiry_rules"), (list, tuple)) or not revision.get(
        "expiry_rules"
    ):
        issues.append(
            issue(
                "revision expiry_rules must be a non-empty list",
                code="invalid_value",
                path=("revision",),
            )
        )
    return issues


def _window_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    window = contract.get("window")
    if not isinstance(window, Mapping):
        return [issue("window must be a mapping", code="invalid_value", path=("window",))]
    issues: list[ValidationIssue] = []
    if not _text(window.get("lag_window")):
        issues.append(
            issue(
                "window lag_window must be non-empty text", code="invalid_value", path=("window",)
            )
        )
    elif parse_lag_window(window.get("lag_window")) is None:
        issues.append(
            issue(
                "window lag_window must be a duration such as 1d, 2h or 30m, "
                f"not {window.get('lag_window')!r}",
                code="invalid_value",
                path=("window", "lag_window"),
            )
        )
    if window.get("late_policy") not in LATE_POLICIES:
        issues.append(
            issue(
                f"unknown late_policy: {window.get('late_policy')!r}",
                code="unknown_value",
                path=("window",),
            )
        )
    return issues


def _gate_issues(contract: Mapping[str, object]) -> list[ValidationIssue]:
    gate = contract.get("gate")
    if not isinstance(gate, Mapping):
        return [issue("gate must be a mapping", code="invalid_value", path=("gate",))]
    issues: list[ValidationIssue] = []
    if not _text(gate.get("blocking_scope")):
        issues.append(
            issue(
                "gate blocking_scope must be non-empty text", code="invalid_value", path=("gate",)
            )
        )
    if gate.get("fail_closed") is not True:
        issues.append(issue("gate must be fail-closed", code="not_fail_closed", path=("gate",)))
    issues.extend(
        issue(
            f"gate {name} must be a non-negative integer, not {gate[name]!r}",
            code="invalid_value",
            path=("gate", name),
        )
        for name in ("flip_threshold", "large_batch_threshold")
        if name in gate and not _non_negative_integer(gate[name])
    )
    return issues


def _non_negative_integer(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, int) and value >= 0


def _section_issues(
    contract: Mapping[str, object], name: str, keys: tuple[str, ...]
) -> list[ValidationIssue]:
    section = contract.get(name)
    if not isinstance(section, Mapping):
        return [issue(f"{name} must be a mapping", code="invalid_value", path=(name,))]
    issues: list[ValidationIssue] = [
        issue(f"{name} missing key: {key}", code="missing_key", path=(name, key))
        for key in keys
        if key not in section
    ]
    if name == "quality" and not isinstance(section.get("checks"), (list, tuple)):
        issues.append(
            issue("quality checks must be a list", code="invalid_value", path=("quality", "checks"))
        )
    return issues


def _has_row_level_as_of(modes: list[object] | tuple[object, ...]) -> bool:
    return any(
        isinstance(entry, Mapping)
        and entry.get("mode") == "as_of"
        and entry.get("row_level") is True
        for entry in modes
    )


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_threshold(value: object) -> bool:
    if value is None or isinstance(value, bool):
        return False
    try:
        threshold = Decimal(str(value))
    except InvalidOperation:
        return False
    return threshold.is_finite() and threshold >= 0
