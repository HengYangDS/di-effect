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
from di_effect_tooling.repo.runtime.skill_activation.policy.module_layout_front_door import (
    collect_module_layout_front_door_issues,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

from ._interface_alignment import collect_interface_alignment_issues
from ._reference_navigation import collect_reference_navigation_issues
from .events import emit_contract_report
from .mcp_profiles import collect_mcp_profile_token_ownership_issues
from .post_checks import collect_post_check_command_issues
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
_MCP_PROFILE_OWNERSHIP_RULE = 'mcp_profile_token_ownership'
_PHASE_CONTRACT_RULE = 'phase_contract'
_REQUIRED_SCOPE_RULE = 'required_scope_coverage'
_REQUESTED_PATH_RULE = 'requested_path_coverage'
_REPO_CLOSURE_RULE = 'repo_path_closure'
_INTERFACE_ALIGNMENT_RULE = 'interface_alignment'
_REFERENCE_NAVIGATION_RULE = 'reference_navigation'
_ALLOWED_BROADCAST_TARGETS = frozenset(
    (
        'build',
        'coordinator',
        'design',
        'guard',
        'knowledge',
        'run',
        'spec',
        'verify',
    )
)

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
    rows_raw = payload.get('skill')
    if not isinstance(rows_raw, list):
        raise TypeError('skill must be an array of tables')
    seen_names: set[str] = set()
    rows: list[dict[str, object]] = []
    for index, raw_row in enumerate(rows_raw):
        if not isinstance(raw_row, Mapping):
            raise TypeError(f'skill[{index}] must be a table')
        row = mapping_or_empty(raw_row)
        name = text_token(row.get('name'))
        if not name:
            raise ValueError(f'skill[{index}].name must be non-empty')
        if name in seen_names:
            raise ValueError(f'duplicate skill contract {name!r}')
        priority = row.get('priority')
        if not isinstance(priority, int) or priority <= 0:
            raise ValueError(f'skill[{index}].priority must be a positive integer')
        normalized_row: dict[str, object] = {
            'name': name,
            'priority': priority,
        }
        for field in _REQUIRED_LIST_FIELDS:
            normalized_row[field] = _require_string_list(
                row.get(field),
                field=f'skill[{index}].{field}',
            )
        rows.append(normalized_row)
        seen_names.add(name)
    rows.sort(key=lambda row: (int(row['priority']), text_token(row['name'])))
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
        'skills': tuple(rows),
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


@lru_cache(maxsize=1)
def _contract_issue_engine() -> PolicyEngine:
    engine = PolicyEngine()
    engine.register(
        PolicyRule(name=_TRACKED_SKILL_RULE, handler=_tracked_skill_rule),
        priority=40,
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


def _phase_contract_rule(context: PolicyContext) -> tuple[ValidationIssue, ...]:
    root = context.get('root')
    rows = tuple(mapping_sequence(context.get('rows')))
    if not isinstance(root, Path):
        return ()
    return _issues_from_messages(
        _collect_phase_contract_issues(root, rows, policy_path=POLICY_PATH),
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


def _collect_phase_contract_issues(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        skill_name = text_token(row.get('name'))
        if not skill_name:
            continue
        issues.extend(
            _collect_phase_contract_row_issues(
                root,
                row,
                skill_name=skill_name,
                policy_path=policy_path,
            )
        )
    return issues


def _collect_phase_contract_row_issues(
    root: Path,
    row: Mapping[str, object],
    *,
    skill_name: str,
    policy_path: Path,
) -> list[str]:
    skill_path = f'skills/{skill_name}/SKILL.md'
    issues = _collect_skill_surface_issues(
        root,
        row,
        skill_name=skill_name,
        skill_path=skill_path,
        policy_path=policy_path,
    )
    broadcast_targets = row.get('broadcast_targets')
    if isinstance(broadcast_targets, tuple):
        for target in broadcast_targets:
            token = text_token(target)
            if token not in _ALLOWED_BROADCAST_TARGETS:
                issues.append(
                    f'{policy_path.as_posix()}: skill activation contract {skill_name!r} uses unsupported broadcast target {token!r}'
                )
    issues.extend(
        collect_module_layout_front_door_issues(
            row,
            skill_name=skill_name,
            policy_path=policy_path,
        )
    )
    issues.extend(
        collect_post_check_command_issues(
            row,
            skill_name=skill_name,
            policy_path=policy_path,
        )
    )
    return issues


def _collect_skill_surface_issues(
    root: Path,
    row: Mapping[str, object],
    *,
    skill_name: str,
    skill_path: str,
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not (root / skill_path).is_file():
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} references missing skill surface {skill_path!r}'
        )
    pre_reads = row.get('pre_reads')
    if not isinstance(pre_reads, tuple):
        return issues
    if skill_path not in pre_reads:
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} must include {skill_path!r} in pre_reads'
        )
    for pre_read in pre_reads:
        token = text_token(pre_read)
        if token and not (root / token).is_file():
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} pre_read path not found: {token}'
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


def _text_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, tuple):
        return ()
    return tuple(token for token in (text_token(item) for item in raw) if token)
