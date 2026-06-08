"""Strict Ruff audit mode helpers.

Responsibility: build strict Ruff commands and interpret Ruff advisory artifacts.
Usage: imported by the strict-audits CLI orchestration module.
Boundary: Ruff-specific command and artifact semantics only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT,
)
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE,
)
from di_effect_tooling.process.commands.argv import build_di_effect_command
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_RUFF_OUTPUT_FILE = 'var/reports/quality/strict-ruff.json'
DEFAULT_RUFF_ADVISORY_RULES_TEXT = ','.join(QUALITY_STRICT_RUFF_ADVISORY_RULES)
DEFAULT_RUFF_ADVISORY_OUTPUT_FILE = str(QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE)
DEFAULT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE = str(QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE)
RUFF_ADVISORY_SUMMARY_SCHEMA = 'di-effect.ruff-advisory-summary.v1'
RUFF_ADVISORY_SUMMARY_SAMPLE_LIMIT = 25
RUFF_ADVISORY_SUMMARY_TOP_FILE_LIMIT = 50
DEFAULT_RUFF_ADVISORY_BUDGET_TOTAL = QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL
DEFAULT_RUFF_ADVISORY_BUDGET_BY_RULE = QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
DEFAULT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT = QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
DEFAULT_RUFF_IGNORED_ADVISORY_RULES_TEXT = ','.join(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES)
DEFAULT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE = str(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE)
DEFAULT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE = str(
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE
)
DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL = QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL
DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE = QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE
DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT = (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT
)
BUDGET_ROW_FIELD_COUNT = 2
PACKAGE_PATH_ROOT_PART_COUNT = 2
UNKNOWN_RUFF_RULE = 'UNKNOWN'
RUFF_IGNORED_ADVISORY_MODE = 'ruff-ignored-advisory'
RUFF_ADVISORY_MODES = frozenset(('ruff-advisory', RUFF_IGNORED_ADVISORY_MODE))
RUFF_CLEAR_IGNORE_CONFIG_OVERRIDE = 'lint.ignore = []'

RuffDiagnostic = Mapping[str, object]
BudgetRows = Sequence[tuple[str, int]]

# ============================================================================
# Public API
# ============================================================================


def build_ruff_command(*, args: object, files: Sequence[str]) -> list[str]:
    """Build the blocking strict Ruff command."""
    return build_di_effect_command(
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        '--force-exclude',
        *_ruff_output_args(args),
        *files,
    )


def build_ruff_advisory_command(
    *,
    args: object,
    files: Sequence[str],
    mode: str = 'ruff-advisory',
) -> list[str]:
    """Build the non-blocking strict Ruff advisory command."""
    advisory_args = (
        [
            '--ruff-config-override',
            RUFF_CLEAR_IGNORE_CONFIG_OVERRIDE,
            '--select',
            ','.join(ruff_advisory_rule_tokens(args, mode=mode)),
        ]
        if mode == RUFF_IGNORED_ADVISORY_MODE
        else ['--extend-select', ','.join(ruff_advisory_rule_tokens(args, mode=mode))]
    )
    return build_di_effect_command(
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        str(getattr(args, 'ruff_config', QUALITY_STRICT_RUFF_CONFIG)),
        '--force-exclude',
        *advisory_args,
        '--exit-zero',
        '--output-format',
        'json',
        '--output-file',
        ruff_advisory_output_file_token(args, mode=mode),
        *files,
    )


def ruff_output_file_token(args: object) -> str:
    """Return the strict Ruff JSON report path token."""
    return str(getattr(args, 'ruff_output_file', DEFAULT_RUFF_OUTPUT_FILE) or '').strip()


def ruff_advisory_output_file_token(args: object, *, mode: str = 'ruff-advisory') -> str:
    """Return the Ruff advisory JSON report path token."""
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        field = 'ruff_ignored_advisory_output_file'
        default = DEFAULT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE
    else:
        field = 'ruff_advisory_output_file'
        default = DEFAULT_RUFF_ADVISORY_OUTPUT_FILE
    return str(
        getattr(
            args,
            field,
            default,
        )
        or ''
    ).strip()


def ruff_advisory_summary_output_file_token(
    args: object,
    *,
    mode: str = 'ruff-advisory',
) -> str:
    """Return the Ruff advisory summary JSON report path token."""
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        field = 'ruff_ignored_advisory_summary_output_file'
        default = DEFAULT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE
    else:
        field = 'ruff_advisory_summary_output_file'
        default = DEFAULT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE
    return str(
        getattr(
            args,
            field,
            default,
        )
        or ''
    ).strip()


def ruff_advisory_rule_tokens(args: object, *, mode: str = 'ruff-advisory') -> tuple[str, ...]:
    """Return normalized Ruff advisory rule selectors."""
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        field = 'ruff_ignored_advisory_rules'
        default = DEFAULT_RUFF_IGNORED_ADVISORY_RULES_TEXT
    else:
        field = 'ruff_advisory_rules'
        default = DEFAULT_RUFF_ADVISORY_RULES_TEXT
    raw = getattr(args, field, default)
    return _rule_tokens(raw)


def required_mode_artifacts_exist(root: Path, *, args: object, mode: str) -> bool:
    """Return whether required Ruff mode artifacts exist for cache reuse."""
    if mode not in {'ruff', *RUFF_ADVISORY_MODES}:
        return True
    for output_file in _ruff_mode_output_file_tokens(args, mode):
        path = Path(output_file)
        resolved = path if path.is_absolute() else root / path
        if not resolved.is_file():
            return False
    return True


def mode_row_exit(mode: str, code: int, *, root: Path, args: object) -> tuple[int, str]:
    """Return the strict-audit row exit code and reason for a Ruff mode result."""
    if mode not in RUFF_ADVISORY_MODES:
        return code, ''
    summary = _write_ruff_advisory_summary(root=root, args=args, mode=mode)
    findings = _summary_total(summary)
    budget_violation_count = _budget_violation_count(summary)
    if code in {0, 1} and budget_violation_count:
        return 1, f'advisory findings: {findings}; budget exceeded: {budget_violation_count}'
    if code == 0:
        return 0, f'advisory findings: {findings}'
    if code == 1:
        return 0, f'advisory findings: {findings}'
    return code, f'advisory runner failed before findings could be accepted: {findings}'


# ============================================================================
# Private Helpers
# ============================================================================


def _write_ruff_advisory_summary(
    *,
    root: Path,
    args: object,
    mode: str,
) -> dict[str, object]:
    """Write and return a deterministic Ruff advisory summary report."""
    output_file = _advisory_output_file_token(args, mode)
    summary = _build_ruff_advisory_summary(
        root=root,
        output_file=output_file,
        rules=_advisory_rule_tokens(args, mode),
        budget_total=_advisory_budget_total(args, mode),
        budget_by_rule=_advisory_budget_by_rule(args, mode),
        budget_by_path_root=_advisory_budget_by_path_root(args, mode),
    )
    summary_output_file = _advisory_summary_output_file_token(args, mode)
    if summary_output_file:
        write_json_document_output(
            root,
            summary_output_file,
            summary,
            indent=2,
            ensure_ascii=True,
            sort_keys=True,
            encoding='utf-8',
            ensure_parent=True,
        )
    return summary


def _ruff_output_args(args: object) -> list[str]:
    output_file = ruff_output_file_token(args)
    if not output_file:
        return []
    return ['--output-format', 'json', '--output-file', output_file]


def _rule_tokens(raw: object) -> tuple[str, ...]:
    raw_values = raw if isinstance(raw, (list, tuple)) else (raw,)
    rules = []
    seen = set()
    for raw_value in raw_values:
        for token in str(raw_value or '').split(','):
            rule = token.strip().upper()
            if rule and rule not in seen:
                rules.append(rule)
                seen.add(rule)
    return tuple(rules)


def _ruff_mode_output_file_tokens(args: object, mode: str) -> tuple[str, ...]:
    if mode in RUFF_ADVISORY_MODES:
        return tuple(
            token
            for token in (
                _advisory_output_file_token(args, mode),
                _advisory_summary_output_file_token(args, mode),
            )
            if token
        )
    output_file = ruff_output_file_token(args)
    return (output_file,) if output_file else ()


def _build_ruff_advisory_summary(
    *,
    root: Path,
    output_file: str,
    rules: Sequence[str],
    budget_total: int | None = DEFAULT_RUFF_ADVISORY_BUDGET_TOTAL,
    budget_by_rule: BudgetRows = DEFAULT_RUFF_ADVISORY_BUDGET_BY_RULE,
    budget_by_path_root: BudgetRows = DEFAULT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT,
) -> dict[str, object]:
    """Build a deterministic summary payload from a Ruff JSON diagnostics artifact."""
    diagnostics, source = _load_ruff_json_diagnostics(root, output_file)
    by_rule: Counter[str] = Counter()
    by_path_root: Counter[str] = Counter()
    by_file: Counter[str] = Counter()
    for diagnostic in diagnostics:
        rule = _diagnostic_rule(diagnostic)
        filename = _diagnostic_filename(root, diagnostic)
        by_rule[rule] += 1
        by_path_root[_path_root(filename)] += 1
        by_file[filename] += 1
    return {
        'schema': RUFF_ADVISORY_SUMMARY_SCHEMA,
        'source': source,
        'rules': list(rules),
        'total': len(diagnostics),
        'by_rule': _counter_rows(by_rule, key='rule'),
        'by_path_root': _counter_rows(by_path_root, key='path_root'),
        'budget': _budget_payload(
            total=len(diagnostics),
            by_rule=by_rule,
            by_path_root=by_path_root,
            budget_total=budget_total,
            budget_by_rule=budget_by_rule,
            budget_by_path_root=budget_by_path_root,
        ),
        'top_files': _counter_rows(
            by_file,
            key='path',
            limit=RUFF_ADVISORY_SUMMARY_TOP_FILE_LIMIT,
        ),
        'samples': _sample_rows(root, diagnostics, limit=RUFF_ADVISORY_SUMMARY_SAMPLE_LIMIT),
    }


def _load_ruff_json_diagnostics(
    root: Path,
    output_file: str,
) -> tuple[list[RuffDiagnostic], dict[str, object]]:
    source: dict[str, object] = {
        'artifact': output_file,
        'status': 'disabled' if not output_file else 'ok',
        'diagnostic_items': 0,
        'ignored_items': 0,
    }
    if not output_file:
        return [], source
    path = Path(output_file)
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        source['status'] = 'missing'
        return [], source
    try:
        payload = load_json_document(resolved, encoding='utf-8')
    except (OSError, ValueError):
        source['status'] = 'invalid'
        return [], source
    if not isinstance(payload, list):
        source['status'] = 'invalid'
        return [], source
    diagnostics = _diagnostic_rows(payload)
    ignored_items = len(payload) - len(diagnostics)
    source['diagnostic_items'] = len(diagnostics)
    source['ignored_items'] = ignored_items
    if ignored_items:
        source['status'] = 'partial'
    return diagnostics, source


def _summary_total(summary: Mapping[str, object]) -> int:
    total = summary.get('total')
    return total if isinstance(total, int) else 0


def _budget_violation_count(summary: Mapping[str, object]) -> int:
    budget = summary.get('budget')
    if not isinstance(budget, Mapping):
        return 0
    budget_mapping = cast('Mapping[str, object]', budget)
    violations = budget_mapping.get('violations')
    return len(violations) if isinstance(violations, list) else 0


def _budget_payload(
    *,
    total: int,
    by_rule: Counter[str],
    by_path_root: Counter[str],
    budget_total: int | None,
    budget_by_rule: BudgetRows,
    budget_by_path_root: BudgetRows,
) -> dict[str, object]:
    total_budget = _total_budget_row(total, budget_total)
    rule_budget = _named_budget_rows(by_rule, name_key='rule', budgets=budget_by_rule)
    path_root_budget = _named_budget_rows(
        by_path_root,
        name_key='path_root',
        budgets=budget_by_path_root,
    )
    violations = _budget_violations(
        total_budget=total_budget,
        rule_budget=rule_budget,
        path_root_budget=path_root_budget,
    )
    enabled = total_budget is not None or bool(rule_budget or path_root_budget)
    return {
        'status': 'exceeded' if violations else 'ok' if enabled else 'disabled',
        'total': total_budget,
        'by_rule': rule_budget,
        'by_path_root': path_root_budget,
        'violations': violations,
    }


def _total_budget_row(total: int, budget_total: int | None) -> dict[str, object] | None:
    if budget_total is None:
        return None
    return _budget_row(actual=total, maximum=budget_total)


def _named_budget_rows(
    counts: Counter[str],
    *,
    name_key: str,
    budgets: BudgetRows,
) -> list[dict[str, object]]:
    if not budgets:
        return []
    budget_map = dict(budgets)
    names = sorted(set(budget_map) | set(counts))
    return [
        {
            name_key: name,
            **_budget_row(actual=int(counts.get(name, 0)), maximum=budget_map.get(name, 0)),
        }
        for name in names
    ]


def _budget_row(*, actual: int, maximum: int) -> dict[str, object]:
    remaining = maximum - actual
    return {
        'actual': actual,
        'max': maximum,
        'remaining': remaining,
        'status': 'exceeded' if remaining < 0 else 'ok',
    }


def _budget_violations(
    *,
    total_budget: Mapping[str, object] | None,
    rule_budget: Sequence[Mapping[str, object]],
    path_root_budget: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    violations = []
    if total_budget is not None and total_budget.get('status') == 'exceeded':
        violations.append({'dimension': 'total', **dict(total_budget)})
    violations.extend(
        {'dimension': 'rule', **dict(row)} for row in rule_budget if row.get('status') == 'exceeded'
    )
    violations.extend(
        {'dimension': 'path_root', **dict(row)}
        for row in path_root_budget
        if row.get('status') == 'exceeded'
    )
    return violations


def _ruff_advisory_budget_total(args: object) -> int | None:
    raw = getattr(args, 'ruff_advisory_budget_total', DEFAULT_RUFF_ADVISORY_BUDGET_TOTAL)
    return raw if isinstance(raw, int) and raw >= 0 else None


def _ruff_advisory_budget_by_rule(args: object) -> BudgetRows:
    raw = getattr(args, 'ruff_advisory_budget_by_rule', DEFAULT_RUFF_ADVISORY_BUDGET_BY_RULE)
    return _normalized_budget_rows(raw, uppercase=True)


def _ruff_advisory_budget_by_path_root(args: object) -> BudgetRows:
    raw = getattr(
        args,
        'ruff_advisory_budget_by_path_root',
        DEFAULT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT,
    )
    return _normalized_budget_rows(raw, uppercase=False)


def _advisory_output_file_token(args: object, mode: str) -> str:
    return ruff_advisory_output_file_token(args, mode=mode)


def _advisory_summary_output_file_token(args: object, mode: str) -> str:
    return ruff_advisory_summary_output_file_token(args, mode=mode)


def _advisory_rule_tokens(args: object, mode: str) -> tuple[str, ...]:
    return ruff_advisory_rule_tokens(args, mode=mode)


def _advisory_budget_total(args: object, mode: str) -> int | None:
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        raw = getattr(
            args,
            'ruff_ignored_advisory_budget_total',
            DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL,
        )
        return raw if isinstance(raw, int) and raw >= 0 else None
    return _ruff_advisory_budget_total(args)


def _advisory_budget_by_rule(args: object, mode: str) -> BudgetRows:
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        raw = getattr(
            args,
            'ruff_ignored_advisory_budget_by_rule',
            DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE,
        )
        return _normalized_budget_rows(raw, uppercase=True)
    return _ruff_advisory_budget_by_rule(args)


def _advisory_budget_by_path_root(args: object, mode: str) -> BudgetRows:
    if mode == RUFF_IGNORED_ADVISORY_MODE:
        raw = getattr(
            args,
            'ruff_ignored_advisory_budget_by_path_root',
            DEFAULT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT,
        )
        return _normalized_budget_rows(raw, uppercase=False)
    return _ruff_advisory_budget_by_path_root(args)


def _normalized_budget_rows(raw: object, *, uppercase: bool) -> tuple[tuple[str, int], ...]:
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        return ()
    rows = []
    for item in raw:
        if not isinstance(item, tuple) or len(item) != BUDGET_ROW_FIELD_COUNT:
            continue
        name, maximum = item
        if not isinstance(name, str) or not isinstance(maximum, int) or maximum < 0:
            continue
        token = name.strip().upper() if uppercase else name.replace('\\', '/').strip()
        if token:
            rows.append((token, maximum))
    return tuple(rows)


def _counter_rows(
    counter: Counter[str],
    *,
    key: str,
    limit: int | None = None,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for name, count in sorted(counter.items(), key=lambda item: (-item[1], item[0])):
        rows.append({key: name, 'count': count})
    return rows[:limit] if limit is not None else rows


def _diagnostic_rows(payload: Sequence[object]) -> list[RuffDiagnostic]:
    rows: list[RuffDiagnostic] = [
        cast('RuffDiagnostic', item) for item in payload if isinstance(item, Mapping)
    ]
    return rows


def _sample_rows(
    root: Path,
    diagnostics: Sequence[RuffDiagnostic],
    *,
    limit: int,
) -> list[dict[str, object]]:
    return [
        _sample_row(root, diagnostic)
        for diagnostic in sorted(diagnostics, key=lambda item: _diagnostic_sort_key(root, item))[
            :limit
        ]
    ]


def _sample_row(root: Path, diagnostic: RuffDiagnostic) -> dict[str, object]:
    location = _diagnostic_location(diagnostic)
    return {
        'rule': _diagnostic_rule(diagnostic),
        'path': _diagnostic_filename(root, diagnostic),
        'line': location[0],
        'column': location[1],
        'message': str(diagnostic.get('message') or ''),
    }


def _diagnostic_sort_key(
    root: Path,
    diagnostic: RuffDiagnostic,
) -> tuple[str, str, int, int, str]:
    line, column = _diagnostic_location(diagnostic)
    return (
        _diagnostic_rule(diagnostic),
        _diagnostic_filename(root, diagnostic),
        line,
        column,
        str(diagnostic.get('message') or ''),
    )


def _diagnostic_rule(diagnostic: RuffDiagnostic) -> str:
    code = diagnostic.get('code')
    rule = str(code or '').strip().upper()
    return rule or UNKNOWN_RUFF_RULE


def _diagnostic_filename(root: Path, diagnostic: RuffDiagnostic) -> str:
    raw_filename = str(diagnostic.get('filename') or '').strip()
    if not raw_filename:
        return '<unknown>'
    path = Path(raw_filename)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()
    return raw_filename.replace('\\', '/')


def _diagnostic_location(diagnostic: RuffDiagnostic) -> tuple[int, int]:
    location = diagnostic.get('location')
    if not isinstance(location, Mapping):
        return 0, 0
    location_mapping = cast('Mapping[str, object]', location)
    return _positive_int(location_mapping.get('row')), _positive_int(location_mapping.get('column'))


def _positive_int(value: object) -> int:
    return value if isinstance(value, int) and value > 0 else 0


def _path_root(path: str) -> str:
    if not path or path == '<unknown>':
        return '<unknown>'
    parts = tuple(part for part in path.replace('\\', '/').split('/') if part)
    if len(parts) >= PACKAGE_PATH_ROOT_PART_COUNT and parts[0] == 'packages':
        return '/'.join(parts[:PACKAGE_PATH_ROOT_PART_COUNT])
    if parts and parts[0] == '.githooks':
        return '.githooks'
    return parts[0] if parts else '<unknown>'
