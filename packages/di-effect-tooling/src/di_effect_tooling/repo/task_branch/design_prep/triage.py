"""Design-prep terminal triage report.

Responsibility: classify retained design-prep terminal entries into semantic follow-up buckets.
Usage: import from task-branch CLI surfaces and agent continuation planning.
Boundary: read-only reporting only; no worktree, branch, OpenSpec, or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.task_branch.design_prep.terminal import (
    build_design_prep_terminal_account,
)

# ============================================================================
# Types and Constants
# ============================================================================

DESIGN_PREP_TRIAGE_SCHEMA_VERSION = 'di-effect.design-prep-triage.v1'
_CLOSED_DISPOSITIONS = frozenset(('closed_absorbed', 'closed_rejected'))
_DEFAULT_MAX_PATHS_PER_BUCKET = 12
_CATEGORY_PRIORITY = {
    'config_policy': 10,
    'rules_surface': 20,
    'skill_surface': 30,
    'openspec_live_truth': 40,
    'docs_metadata_control': 50,
    'decision_record': 60,
    'architecture_doc': 70,
    'operations_blueprint': 80,
    'guide_doc': 90,
    'planning_doc': 95,
    'package_agent_surface': 100,
    'package_docos_surface': 110,
    'package_policy_surface': 120,
    'package_work_tracking_surface': 130,
    'package_other_code': 140,
    'test_surface': 150,
    'generated_projection': 900,
    'post_lts_deferred': 910,
    'unknown': 990,
}
_ACTION_BY_CATEGORY = {
    'config_policy': 'open_config_policy_slice',
    'rules_surface': 'open_rules_slice',
    'skill_surface': 'open_skill_slice',
    'openspec_live_truth': 'open_openspec_truth_slice',
    'docs_metadata_control': 'review_docos_metadata_delta',
    'decision_record': 'review_decision_record_delta',
    'architecture_doc': 'review_architecture_design_delta',
    'operations_blueprint': 'review_operations_blueprint_delta',
    'guide_doc': 'review_guide_delta',
    'planning_doc': 'review_planning_delta',
    'package_agent_surface': 'open_agent_surface_code_slice',
    'package_docos_surface': 'open_docos_code_slice',
    'package_policy_surface': 'open_policy_code_slice',
    'package_work_tracking_surface': 'open_work_tracking_code_slice',
    'package_other_code': 'open_py36_candidate_slice',
    'test_surface': 'open_test_proof_slice',
    'generated_projection': 'reject_or_regenerate_projection',
    'post_lts_deferred': 'defer_to_post_lts_pack',
    'unknown': 'manual_review_before_slice',
}
_PATH_CATEGORY_RULES = (
    (('.config/',), 'config_policy'),
    (('rules/',), 'rules_surface'),
    (('skills/',), 'skill_surface'),
    (('openspec/',), 'openspec_live_truth'),
    (('docs/_meta/',), 'docs_metadata_control'),
    (('docs/adr/', 'docs/dec/'), 'decision_record'),
    (('docs/architecture/',), 'architecture_doc'),
    (('docs/operations/',), 'operations_blueprint'),
    (('docs/guides/', 'docs/onboarding/'), 'guide_doc'),
    (('docs/planning/', 'docs/studies/', 'docs/zones/'), 'planning_doc'),
    (('tests/',), 'test_surface'),
)

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_triage_report(
    primary_root: Path,
    *,
    design_prep_root: Optional[Path] = None,
    resolution_policy_path: Optional[Path] = None,
    include_closed: bool = False,
    max_paths_per_bucket: int = _DEFAULT_MAX_PATHS_PER_BUCKET,
) -> Mapping[str, object]:
    """Build a read-only semantic triage report for retained design-prep material."""
    root = Path(primary_root).resolve()
    terminal = build_design_prep_terminal_account(
        root,
        design_prep_root=design_prep_root,
        resolution_policy_path=resolution_policy_path,
        max_entries=-1,
    )
    entries = tuple(
        _triage_entry(entry)
        for entry in (_mapping(item) for item in _sequence(terminal.get('entries')))
        if _include_entry(entry, include_closed=include_closed)
    )
    buckets = _triage_buckets(entries, max_paths_per_bucket=max_paths_per_bucket)
    open_buckets = tuple(
        bucket for bucket in buckets if str(bucket.get('disposition_group') or '') != 'closed'
    )
    return {
        'schema_version': DESIGN_PREP_TRIAGE_SCHEMA_VERSION,
        'primary_root': root.as_posix(),
        'design_prep_root': terminal.get('design_prep_root') or '',
        'design_prep_branch': terminal.get('design_prep_branch') or '',
        'terminal_schema_version': terminal.get('schema_version') or '',
        'terminal_accounted_entry_count': _int_token(terminal.get('accounted_entry_count')),
        'include_closed': bool(include_closed),
        'entry_count': len(entries),
        'bucket_count': len(buckets),
        'open_bucket_count': len(open_buckets),
        'category_counts': _counts(str(entry.get('category') or '') for entry in entries),
        'action_counts': _counts(str(bucket.get('recommended_action') or '') for bucket in buckets),
        'disposition_counts': _counts(str(entry.get('disposition') or '') for entry in entries),
        'recommended_bucket_ids': tuple(
            str(bucket.get('bucket_id') or '')
            for bucket in open_buckets
            if bool(bucket.get('current_lts_actionable'))
        )[:12],
        'buckets': buckets,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'claims_absorption': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _include_entry(entry: Mapping[str, object], *, include_closed: bool) -> bool:
    disposition = str(entry.get('disposition') or '')
    return bool(include_closed) or disposition not in _CLOSED_DISPOSITIONS


def _triage_entry(entry: Mapping[str, object]) -> Mapping[str, object]:
    path = str(entry.get('path') or '')
    category = _category(path, entry)
    return {
        'path': path,
        'category': category,
        'recommended_action': _ACTION_BY_CATEGORY.get(category, 'manual_review_before_slice'),
        'disposition': entry.get('disposition') or '',
        'disposition_group': _disposition_group(str(entry.get('disposition') or '')),
        'classification': entry.get('classification') or '',
        'top_level': entry.get('top_level') or _top_level(path),
        'status_kind': entry.get('status_kind') or '',
        'requires_openspec': bool(entry.get('requires_openspec')),
        'current_lts_actionable': str(entry.get('disposition') or '')
        in (
            'queued_design_fact',
            'queued_py36_candidate',
        ),
    }


def _category(path: str, entry: Mapping[str, object]) -> str:
    disposition = str(entry.get('disposition') or '')
    if disposition == 'deferred_post_lts':
        return 'post_lts_deferred'
    if _is_generated_projection(path):
        return 'generated_projection'
    for prefixes, category in _PATH_CATEGORY_RULES:
        if path.startswith(prefixes):
            return category
    if path.startswith('packages/'):
        return _package_category(path)
    return 'unknown'


def _is_generated_projection(path: str) -> bool:
    generated_prefixes = (
        'docs/_generated/',
        'docs/api/',
        'docs/adr/reports/',
        'var/reports/',
    )
    generated_paths = frozenset(
        (
            'docs/_meta/agent_manifest.json',
            'docs/_meta/catalog.json',
            'docs/_meta/health-report.md',
        )
    )
    return path in generated_paths or path.startswith(generated_prefixes)


def _package_category(path: str) -> str:
    if '/agents/' in path or '/agent_' in path or '/control_plane/' in path:
        return 'package_agent_surface'
    if '/docos/' in path or '/docs/' in path:
        return 'package_docos_surface'
    if '/policy/' in path or '/governance/' in path:
        return 'package_policy_surface'
    if '/work_tracking/' in path or '/task_' in path:
        return 'package_work_tracking_surface'
    return 'package_other_code'


def _disposition_group(disposition: str) -> str:
    if disposition in _CLOSED_DISPOSITIONS:
        return 'closed'
    if disposition == 'deferred_post_lts':
        return 'deferred'
    return 'open'


def _triage_buckets(
    entries: Sequence[Mapping[str, object]],
    *,
    max_paths_per_bucket: int,
) -> Tuple[Mapping[str, object], ...]:
    grouped: Dict[Tuple[str, str, str], List[Mapping[str, object]]] = {}
    for entry in entries:
        key = (
            str(entry.get('category') or 'unknown'),
            str(entry.get('disposition_group') or 'open'),
            str(entry.get('top_level') or 'unknown'),
        )
        grouped.setdefault(key, []).append(entry)
    rows = []
    path_limit = _limit(max_paths_per_bucket)
    for key, bucket in grouped.items():
        category, disposition_group, top_level = key
        ordered_paths = sorted(str(entry.get('path') or '') for entry in bucket)
        path_preview = ordered_paths if path_limit is None else ordered_paths[:path_limit]
        rows.append(
            {
                'bucket_id': _bucket_id(category, disposition_group, top_level),
                'category': category,
                'disposition_group': disposition_group,
                'top_level': top_level,
                'count': len(bucket),
                'recommended_action': _ACTION_BY_CATEGORY.get(
                    category,
                    'manual_review_before_slice',
                ),
                'current_lts_actionable': any(
                    bool(entry.get('current_lts_actionable')) for entry in bucket
                ),
                'requires_openspec_count': sum(
                    1 for entry in bucket if bool(entry.get('requires_openspec'))
                ),
                'disposition_counts': _counts(
                    str(entry.get('disposition') or '') for entry in bucket
                ),
                'status_kind_counts': _counts(
                    str(entry.get('status_kind') or '') for entry in bucket
                ),
                'path_preview': tuple(path_preview),
                'omitted_path_count': max(0, len(ordered_paths) - len(path_preview)),
            }
        )
    return tuple(sorted(rows, key=_bucket_sort_key))


def _bucket_sort_key(bucket: Mapping[str, object]) -> Tuple[int, str, str, str]:
    category = str(bucket.get('category') or 'unknown')
    return (
        _CATEGORY_PRIORITY.get(category, 1000),
        str(bucket.get('disposition_group') or ''),
        str(bucket.get('top_level') or ''),
        str(bucket.get('bucket_id') or ''),
    )


def _bucket_id(category: str, disposition_group: str, top_level: str) -> str:
    return 'design-prep-triage/{}/{}/{}'.format(
        _slug(category),
        _slug(disposition_group),
        _slug(top_level or 'unknown'),
    )


def _slug(value: str) -> str:
    chars = []
    for char in str(value or '').strip().lower():
        if char.isalnum():
            chars.append(char)
        elif char in ('-', '_', '.', '/'):
            chars.append('-')
        else:
            chars.append('-')
    text = ''.join(chars).strip('-')
    while '--' in text:
        text = text.replace('--', '-')
    return text or 'unknown'


def _top_level(path_text: str) -> str:
    return str(path_text or '').split('/', 1)[0]


def _limit(value: Optional[int]) -> Optional[int]:
    if value is None:
        return None
    parsed = int(value)
    if parsed < 0:
        return None
    return parsed


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: Dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    if isinstance(value, bytes):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
