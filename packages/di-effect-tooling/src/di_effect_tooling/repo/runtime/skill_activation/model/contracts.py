"""Skill-activation contract loading and coverage governance.

Responsibility: load tracked skill-activation contracts and enforce governed repo coverage.
Usage: import from guidance checks or activation payload owners that need canonical contract rows.
Boundary: reads tracked policy + skill files only; manifest I/O and scope authority stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import cast

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.safe import attempt
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

from ._interface_alignment import collect_interface_alignment_issues
from ._reference_navigation import collect_reference_navigation_issues
from .contract_rules.phase import collect_phase_contract_issues
from .contract_rules.subject import OPTIONAL_LIST_FIELDS
from .contract_rules.subject import SUBJECT_CONTRACT_FIELDS
from .contract_rules.subject import collect_overlap_contract_issues
from .contract_rules.subject import collect_retired_skill_name_issues
from .contract_rules.subject import collect_subject_contract_issues
from .contract_rules.subject import subject_contract_enabled
from .events import emit_contract_report
from .mcp_profiles import collect_mcp_profile_token_ownership_issues
from .repo_closure import collect_repo_path_contract_issues
from .scope import activation_scope_paths
from .scope import match_skill_names

# ============================================================================
# Types and Constants
# ============================================================================

POLICY_PATH = Path('.config/tooling/repo/skill_activation_contracts.toml')
_REQUIRED_LIST_FIELDS = (
    'intent_tokens',
    'path_globs',
    'pre_reads',
    'during_rules',
    'post_checks',
    'broadcast_targets',
    'closure_artifacts',
)
_REQUIRED_SKILL_PREFIX = 'di-effect-'
_TRACKED_SKILL_RULE = 'tracked_skill_coverage'
_SUBJECT_CONTRACT_RULE = 'subject_contract'
_OVERLAP_CONTRACT_RULE = 'overlap_contract'
_MCP_PROFILE_OWNERSHIP_RULE = 'mcp_profile_token_ownership'
_PHASE_CONTRACT_RULE = 'phase_contract'
_REQUIRED_SCOPE_RULE = 'required_scope_coverage'
_REQUESTED_PATH_RULE = 'requested_path_coverage'
_REPO_CLOSURE_RULE = 'repo_path_closure'
_INTERFACE_ALIGNMENT_RULE = 'interface_alignment'
_REFERENCE_NAVIGATION_RULE = 'reference_navigation'
_RETIRED_SKILL_NAME_RULE = 'retired_skill_name_residue'

# ============================================================================
# Public API
# ============================================================================


def load_contract_payload(root: Path) -> dict[str, object]:
    """Load and normalize the tracked skill-activation contract payload."""
    payload = mapping_or_empty(load_toml_mapping(root / POLICY_PATH, encoding='utf-8'))
    meta_raw = payload.get('meta', {})
    if not isinstance(meta_raw, Mapping):
        raise TypeError('meta must be a table')
    meta = mapping_or_empty(meta_raw)
    coverage_raw = payload.get('coverage', {})
    if not isinstance(coverage_raw, Mapping):
        raise TypeError('coverage must be a table')
    coverage = mapping_or_empty(coverage_raw)
    required_roots = _require_string_list(
        coverage.get('required_roots'),
        field='coverage.required_roots',
    )
    required_paths = _optional_string_list(
        coverage,
        field='coverage.required_paths',
    )
    retired = _retired_contract_section(payload.get('retired'))
    meta_version = meta.get('version')
    return {
        'policy_path': POLICY_PATH.as_posix(),
        'meta': {
            'version': int(meta_version) if isinstance(meta_version, int) else 0,
            'owner': text_token(meta.get('owner')),
            'updated': text_token(meta.get('updated')),
        },
        'required_roots': required_roots,
        'required_paths': required_paths,
        'retired': retired,
        'skills': _normalize_skill_rows(payload.get('skill')),
    }


def collect_contract_issues(
    root: Path,
    *,
    paths: Sequence[str] = (),
    enforce_repo_closure: bool | None = None,
) -> list[str]:
    """Collect skill-activation contract issues for one repository root."""
    report = collect_contract_report(
        root,
        paths=paths,
        enforce_repo_closure=enforce_repo_closure,
    )
    return [entry.message for entry in report.issues]


def collect_contract_report(
    root: Path,
    *,
    paths: Sequence[str] = (),
    enforce_repo_closure: bool | None = None,
) -> ValidationReport:
    """Collect skill-activation contract issues as one core validation report."""
    normalized_paths = activation_scope_paths(paths)
    require_repo_closure = (
        not normalized_paths if enforce_repo_closure is None else bool(enforce_repo_closure)
    )
    load_result = _load_contract_payload_result(root)
    if isinstance(load_result, Failure):
        report = cast(ValidationReport, load_result.error)
        return emit_contract_report(
            report,
            normalized_paths=normalized_paths,
            require_repo_closure=require_repo_closure,
            policy_path=POLICY_PATH.as_posix(),
            contract=None,
        )
    contract = load_result.unwrap()
    rows = tuple(mapping_sequence(contract.get('skills')))
    context = PolicyContext(
        data={
            'root': root,
            'contract': contract,
            'rows': rows,
            'contract_names': frozenset(
                str(row['name']) for row in rows if isinstance(row, Mapping)
            ),
            'normalized_paths': normalized_paths,
            'require_repo_closure': require_repo_closure,
        }
    )
    report = ValidationReport(_contract_issue_engine().evaluate(context))
    return emit_contract_report(
        report,
        normalized_paths=normalized_paths,
        require_repo_closure=require_repo_closure,
        policy_path=str(contract.get('policy_path') or POLICY_PATH.as_posix()),
        contract=contract,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_contract_payload_result(root: Path) -> Result[ValidationReport, dict[str, object]]:
    policy_file = root / POLICY_PATH
    if not policy_file.is_file():
        return Result.failure(
            ValidationReport(
                (
                    issue(
                        f'{POLICY_PATH.as_posix()}: policy file not found',
                        code='skill_activation_contract.policy_file_missing',
                        key='policy_file_missing',
                        path=(POLICY_PATH.as_posix(),),
                    ),
                )
            )
        )
    load_result = attempt(load_contract_payload, root)
    if isinstance(load_result, Failure):
        exc = load_result.error
        return Result.failure(
            ValidationReport(
                (
                    issue(
                        f'{POLICY_PATH.as_posix()}: invalid contract payload: {exc}',
                        code='skill_activation_contract.invalid_payload',
                        key='invalid_payload',
                        path=(POLICY_PATH.as_posix(),),
                        meta={'exception_type': type(exc).__name__},
                    ),
                )
            )
        )
    return Result.success(load_result.unwrap())


def _normalize_skill_rows(rows_raw: object) -> tuple[dict[str, object], ...]:
    if not isinstance(rows_raw, list):
        raise TypeError('skill must be an array of tables')
    seen_names: set[str] = set()
    rows: list[dict[str, object]] = []
    for index, raw_row in enumerate(rows_raw):
        row = _normalize_skill_contract_row(raw_row, index=index)
        name = text_token(row.get('name'))
        if name in seen_names:
            raise ValueError(f'duplicate skill contract {name!r}')
        rows.append(row)
        seen_names.add(name)
    rows.sort(key=lambda row: (int(row['priority']), text_token(row['name'])))
    return tuple(rows)


def _normalize_skill_contract_row(raw_row: object, *, index: int) -> dict[str, object]:
    if not isinstance(raw_row, Mapping):
        raise TypeError(f'skill[{index}] must be a table')
    row = mapping_or_empty(raw_row)
    name = text_token(row.get('name'))
    if not name:
        raise ValueError(f'skill[{index}].name must be non-empty')
    priority = row.get('priority')
    if not isinstance(priority, int) or priority <= 0:
        raise ValueError(f'skill[{index}].priority must be a positive integer')
    normalized_row: dict[str, object] = {
        'name': name,
        'priority': priority,
    }
    for field in SUBJECT_CONTRACT_FIELDS:
        normalized_row[field] = text_token(row.get(field))
    for field in _REQUIRED_LIST_FIELDS:
        normalized_row[field] = _require_string_list(
            row.get(field),
            field=f'skill[{index}].{field}',
        )
    for field in OPTIONAL_LIST_FIELDS:
        normalized_row[field] = _optional_row_string_list(
            row,
            field=f'skill[{index}].{field}',
        )
    return normalized_row


@lru_cache(maxsize=1)
def _contract_issue_engine() -> PolicyEngine:
    engine = PolicyEngine()
    engine.register(
        PolicyRule(name=_TRACKED_SKILL_RULE, handler=_tracked_skill_rule),
        priority=40,
    )
    engine.register(
        PolicyRule(name=_SUBJECT_CONTRACT_RULE, handler=_subject_contract_rule),
        priority=38,
    )
    engine.register(
        PolicyRule(name=_OVERLAP_CONTRACT_RULE, handler=_overlap_contract_rule),
        priority=37,
    )
    engine.register(
        PolicyRule(name=_MCP_PROFILE_OWNERSHIP_RULE, handler=_mcp_profile_token_ownership_rule),
        priority=36,
    )
    engine.register(
        PolicyRule(name=_PHASE_CONTRACT_RULE, handler=_phase_contract_rule),
        priority=35,
    )
    engine.register(
        PolicyRule(name=_INTERFACE_ALIGNMENT_RULE, handler=_interface_alignment_rule),
        priority=34,
    )
    engine.register(
        PolicyRule(name=_REFERENCE_NAVIGATION_RULE, handler=_reference_navigation_rule),
        priority=33,
    )
    engine.register(
        PolicyRule(name=_RETIRED_SKILL_NAME_RULE, handler=_retired_skill_name_rule),
        priority=32,
    )
    engine.register(
        PolicyRule(name=_REQUIRED_SCOPE_RULE, handler=_required_scope_rule),
        priority=30,
    )
    engine.register(
        PolicyRule(name=_REQUESTED_PATH_RULE, handler=_requested_path_rule),
        priority=20,
    )
    engine.register(
        PolicyRule(name=_REPO_CLOSURE_RULE, handler=_repo_closure_rule),
        priority=10,
    )
    return engine


def _tracked_skill_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    contract_names = context.get('contract_names')
    if not isinstance(root, Path) or not isinstance(contract_names, frozenset):
        return ()
    return _issues_from_messages(
        _collect_tracked_skill_issues(
            root,
            set(contract_names),
            required_skill_prefix=_REQUIRED_SKILL_PREFIX,
        ),
        code='skill_activation_contract.tracked_skill_coverage',
        key=_TRACKED_SKILL_RULE,
    )


def _mcp_profile_token_ownership_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        collect_mcp_profile_token_ownership_issues(root, rows, policy_path=POLICY_PATH),
        code='skill_activation_contract.mcp_profile_token_ownership',
        key=_MCP_PROFILE_OWNERSHIP_RULE,
    )


def _subject_contract_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    contract = context.get('contract')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not isinstance(contract, Mapping) or not subject_contract_enabled(contract):
        return ()
    contract_names = frozenset(str(row['name']) for row in rows if isinstance(row.get('name'), str))
    return _issues_from_messages(
        collect_subject_contract_issues(rows, contract_names, policy_path=POLICY_PATH),
        code='skill_activation_contract.subject_contract',
        key=_SUBJECT_CONTRACT_RULE,
    )


def _overlap_contract_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    contract = context.get('contract')
    rows = tuple(mapping_sequence(context.get('rows')))
    require_repo_closure = context.get('require_repo_closure')
    if (
        not isinstance(root, Path)
        or not isinstance(contract, Mapping)
        or not subject_contract_enabled(contract)
        or not require_repo_closure
    ):
        return ()
    return _issues_from_messages(
        collect_overlap_contract_issues(root, rows, policy_path=POLICY_PATH),
        code='skill_activation_contract.overlap_contract',
        key=_OVERLAP_CONTRACT_RULE,
    )


def _phase_contract_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        collect_phase_contract_issues(root, rows, policy_path=POLICY_PATH),
        code='skill_activation_contract.phase_contract',
        key=_PHASE_CONTRACT_RULE,
    )


def _interface_alignment_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    if not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        collect_interface_alignment_issues(root),
        code='skill_activation_contract.interface_alignment',
        key=_INTERFACE_ALIGNMENT_RULE,
    )


def _reference_navigation_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    if not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        collect_reference_navigation_issues(root),
        code='skill_activation_contract.reference_navigation',
        key=_REFERENCE_NAVIGATION_RULE,
    )


def _retired_skill_name_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    contract = context.get('contract')
    if not isinstance(root, Path) or not isinstance(contract, Mapping):
        return ()
    if not subject_contract_enabled(contract):
        return ()
    return _issues_from_messages(
        collect_retired_skill_name_issues(root, contract, policy_path=POLICY_PATH),
        code='skill_activation_contract.retired_skill_name_residue',
        key=_RETIRED_SKILL_NAME_RULE,
    )


def _required_scope_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    contract = context.get('contract')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not isinstance(contract, Mapping):
        return ()
    return _issues_from_messages(
        _collect_required_scope_issues(mapping_or_empty(contract), rows, policy_path=POLICY_PATH),
        code='skill_activation_contract.required_scope_coverage',
        key=_REQUIRED_SCOPE_RULE,
    )


def _requested_path_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    rows = tuple(mapping_sequence(context.get('rows')))
    normalized_paths = _text_tuple(context.get('normalized_paths'))
    if not normalized_paths:
        return ()
    return _issues_from_messages(
        _collect_requested_path_issues(
            rows,
            normalized_paths,
        ),
        code='skill_activation_contract.requested_path_coverage',
        key=_REQUESTED_PATH_RULE,
    )


def _repo_closure_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    require_repo_closure = context.get('require_repo_closure')
    root = context.get('root')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not require_repo_closure or not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        collect_repo_path_contract_issues(root, rows, policy_path=POLICY_PATH),
        code='skill_activation_contract.repo_path_closure',
        key=_REPO_CLOSURE_RULE,
    )


def _issues_from_messages(
    messages: Sequence[str],
    *,
    code: str,
    key: str,
) -> tuple[ValidationIssue, ...]:
    return tuple(issue(message, code=code, key=key) for message in messages)


def _collect_tracked_skill_issues(
    root: Path,
    contract_names: set,
    *,
    required_skill_prefix: str,
) -> list[str]:
    issues: list[str] = []
    for skill_name in _iter_repo_skill_names(root, required_skill_prefix=required_skill_prefix):
        if skill_name not in contract_names:
            issues.append(
                f'{skill_name}: missing activation contract row for tracked repository skill'
            )
            continue
        interface_path = root / 'skills' / skill_name / 'agents' / 'interface.yaml'
        if not interface_path.is_file():
            issues.append(
                f'skills/{skill_name}/agents/interface.yaml: tracked repository skill is missing its canonical interface'
            )
    return issues


def _collect_required_scope_issues(
    contract: Mapping[str, object],
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    required_roots = _text_tuple(contract.get('required_roots'))
    for root_token in required_roots:
        if any(_row_covers_root(str(root_token), row) for row in rows):
            continue
        issues.append(
            f'{policy_path.as_posix()}: no skill activation contract covers required root {root_token!r}'
        )
    required_paths = _text_tuple(contract.get('required_paths'))
    for required_path in required_paths:
        if match_skill_names(rows, str(required_path)):
            continue
        issues.append(
            f'{policy_path.as_posix()}: no skill activation contract covers required path {required_path!r}'
        )
    return issues


def _collect_requested_path_issues(
    rows: Sequence[Mapping[str, object]],
    paths: Sequence[str],
) -> list[str]:
    issues: list[str] = []
    for raw_path in paths:
        if match_skill_names(rows, raw_path):
            continue
        issues.append(f'{raw_path}: no tracked skill activation contract matches this path')
    return issues


def _iter_repo_skill_names(root: Path, *, required_skill_prefix: str) -> tuple[str, ...]:
    skill_root = root / 'skills'
    if not skill_root.is_dir():
        return ()
    names: list[str] = []
    for skill_dir in sorted(skill_root.glob(f'{required_skill_prefix}*')):
        if not skill_dir.is_dir():
            continue
        if not (skill_dir / 'SKILL.md').is_file():
            continue
        if not skill_dir.name.startswith(required_skill_prefix):
            continue
        names.append(skill_dir.name)
    return tuple(names)


def _row_covers_root(root_token: str, row: Mapping[str, object]) -> bool:
    path_globs = row.get('path_globs')
    if not isinstance(path_globs, tuple):
        return False
    for pattern in path_globs:
        text = str(pattern)
        if text == root_token or text.startswith(root_token + '/'):
            return True
    return False


def _require_string_list(value: object, *, field: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError(f'{field} must be a list[str]')
    items = normalize_str_sequence((str(raw) for raw in value), field=field)
    if not items:
        raise ValueError(f'{field} must be non-empty')
    return items


def _optional_string_list(section: Mapping[str, object], *, field: str) -> tuple[str, ...]:
    key = field.rsplit('.', 1)[-1]
    if key not in section:
        return ()
    return _require_string_list(section.get(key), field=field)


def _optional_row_string_list(row: Mapping[str, object], *, field: str) -> tuple[str, ...]:
    key = field.rsplit('.', 1)[-1]
    if key not in row:
        return ()
    value = row.get(key)
    if not isinstance(value, list):
        raise TypeError(f'{field} must be a list[str]')
    return normalize_str_sequence((str(raw) for raw in value), field=field)


def _retired_contract_section(raw: object) -> dict[str, object]:
    if raw is None:
        return {'skill_names': ()}
    if not isinstance(raw, Mapping):
        raise TypeError('retired must be a table')
    retired = mapping_or_empty(raw)
    return {
        'skill_names': _optional_string_list(retired, field='retired.skill_names'),
    }


def _text_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, tuple):
        return ()
    return tuple(token for token in (text_token(item) for item in raw) if token)
