"""Subject-owned skill portfolio contract checks.

Responsibility: validate versioned subject ownership, skill composition, and retired names.
Usage: called by skill activation contract policy rules.
Boundary: pure contract validation plus tracked-path reads for overlap and retired-name scans.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.runtime.skill_activation.model.scope import match_skill_names
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

SUBJECT_CONTRACT_VERSION = 2
SUBJECT_CONTRACT_FIELDS = (
    'subject',
    'operation',
    'authority',
    'lifecycle',
)
OPTIONAL_LIST_FIELDS = (
    'may_coactivate',
    'supports',
    'excludes',
)
_ALLOWED_AUTHORITIES = frozenset(('action', 'primary', 'supporting'))
_ALLOWED_LIFECYCLES = frozenset(('active', 'retiring', 'retired'))
_RETIRED_SCAN_PATH_PREFIXES = (
    'AGENTS.md',
    'README.md',
    'docs/',
    'rules/',
    'skills/',
)
_RETIRED_SCAN_SUFFIXES = frozenset(('.md', '.toml', '.yaml', '.yml', '.json'))

# ============================================================================
# Public API
# ============================================================================


def subject_contract_enabled(contract: Mapping[str, object]) -> bool:
    """Return whether the loaded activation contract uses subject-contract rules."""
    meta = mapping_or_empty(contract.get('meta'))
    return int_value(meta.get('version'), default=0) >= SUBJECT_CONTRACT_VERSION


def collect_subject_contract_issues(
    rows: Sequence[Mapping[str, object]],
    contract_names: frozenset[str],
    *,
    policy_path: Path,
) -> list[str]:
    """Collect V2 subject ownership and relation target issues."""
    issues: list[str] = []
    primary_owners: dict[str, list[str]] = {}
    for row in rows:
        skill_name = text_token(row.get('name'))
        if not skill_name:
            continue
        issues.extend(_collect_subject_field_issues(row, skill_name, policy_path=policy_path))
        authority = text_token(row.get('authority'))
        lifecycle = text_token(row.get('lifecycle'))
        subject = text_token(row.get('subject'))
        if subject and authority == 'primary' and lifecycle != 'retired':
            primary_owners.setdefault(subject, []).append(skill_name)
        issues.extend(
            _collect_relation_target_issues(
                row,
                skill_name=skill_name,
                contract_names=contract_names,
                policy_path=policy_path,
            )
        )
        if authority == 'action':
            supports = _text_tuple(row.get('supports'))
            if not supports:
                issues.append(
                    f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
                    'with authority action must declare at least one supports target'
                )
    for subject, owners in sorted(primary_owners.items()):
        if len(owners) <= 1:
            continue
        owners_text = ', '.join(repr(owner) for owner in sorted(owners))
        issues.append(
            f'{policy_path.as_posix()}: subject {subject!r} has multiple primary skill owners: '
            f'{owners_text}'
        )
    return issues


def collect_overlap_contract_issues(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> list[str]:
    """Collect undeclared overlap issues for tracked repository paths."""
    tracked_paths = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked_paths is None:
        return [
            f'{policy_path.as_posix()}: unable to collect tracked repo paths via `git ls-files -- .`'
        ]
    issues: list[str] = []
    seen_pairs: set[tuple[str, str]] = set()
    for path in tracked_paths:
        rel_path = path.resolve().relative_to(root.resolve()).as_posix()
        matched = tuple(match_skill_names(rows, rel_path))
        if len(matched) <= 1:
            continue
        for left_index, left in enumerate(matched):
            for right in matched[left_index + 1 :]:
                pair = (left, right) if left <= right else (right, left)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                if _pair_has_declared_relation(rows, pair[0], pair[1]):
                    continue
                issues.append(
                    f'{policy_path.as_posix()}: skill activation contracts {pair[0]!r} and '
                    f'{pair[1]!r} overlap on {rel_path!r} without may_coactivate, supports, '
                    'or excludes'
                )
    return issues


def collect_retired_skill_name_issues(
    root: Path,
    contract: Mapping[str, object],
    *,
    policy_path: Path,
) -> list[str]:
    """Collect retired skill-name residue issues from active agent surfaces."""
    retired = mapping_or_empty(contract.get('retired'))
    retired_names = _text_tuple(retired.get('skill_names'))
    if not retired_names:
        return []
    try:
        tracked_paths = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    except RuntimeError as exc:
        return [f'{policy_path.as_posix()}: {exc}']
    if tracked_paths is None:
        return [
            f'{policy_path.as_posix()}: unable to collect tracked repo paths via `git ls-files -- .`'
        ]
    issues: list[str] = []
    for path in tracked_paths:
        rel_path = path.resolve().relative_to(root.resolve()).as_posix()
        if not _is_retired_name_scan_path(rel_path):
            continue
        if not path.is_file() or path.suffix.lower() not in _RETIRED_SCAN_SUFFIXES:
            continue
        text = read_text(path, encoding='utf-8')
        for retired_name in retired_names:
            if retired_name not in text:
                continue
            issues.append(
                f'{rel_path}: retired skill name {retired_name!r} remains in active skill surface'
            )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_subject_field_issues(
    row: Mapping[str, object],
    skill_name: str,
    *,
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    for field in SUBJECT_CONTRACT_FIELDS:
        if not text_token(row.get(field)):
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
                f'must declare {field}'
            )
    authority = text_token(row.get('authority'))
    if authority and authority not in _ALLOWED_AUTHORITIES:
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
            f'authority {authority!r} must be one of {tuple(sorted(_ALLOWED_AUTHORITIES))!r}'
        )
    lifecycle = text_token(row.get('lifecycle'))
    if lifecycle and lifecycle not in _ALLOWED_LIFECYCLES:
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
            f'lifecycle {lifecycle!r} must be one of {tuple(sorted(_ALLOWED_LIFECYCLES))!r}'
        )
    return issues


def _collect_relation_target_issues(
    row: Mapping[str, object],
    *,
    skill_name: str,
    contract_names: frozenset[str],
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    for field in OPTIONAL_LIST_FIELDS:
        for target in _text_tuple(row.get(field)):
            if target in contract_names:
                continue
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
                f'{field} references unknown skill {target!r}'
            )
    return issues


def _pair_has_declared_relation(
    rows: Sequence[Mapping[str, object]],
    left: str,
    right: str,
) -> bool:
    index = {text_token(row.get('name')): row for row in rows if text_token(row.get('name'))}
    left_row = index.get(left, {})
    right_row = index.get(right, {})
    return right in _row_relation_targets(left_row) or left in _row_relation_targets(right_row)


def _row_relation_targets(row: Mapping[str, object]) -> frozenset[str]:
    targets: set[str] = set()
    for field in OPTIONAL_LIST_FIELDS:
        targets.update(_text_tuple(row.get(field)))
    return frozenset(targets)


def _is_retired_name_scan_path(rel_path: str) -> bool:
    return any(
        rel_path == prefix or rel_path.startswith(prefix) for prefix in _RETIRED_SCAN_PATH_PREFIXES
    )


def _text_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, tuple):
        return ()
    return tuple(token for token in (text_token(item) for item in raw) if token)
