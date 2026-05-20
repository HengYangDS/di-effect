"""Design-prep deferred post-LTS pack ledger.

Responsibility: group retained deferred design-prep slices into bounded future packs.
Usage: import from design-prep CLI surfaces and the global execution capsule.
Boundary: read-only projection only; no worktree, branch, OpenSpec, or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.task_branch.design_prep.slices import DESIGN_PREP_RESOLUTION_POLICY_REF
from di_effect_tooling.repo.task_branch.design_prep.slices import DESIGN_PREP_SLICE_REPORT_REF
from di_effect_tooling.repo.task_branch.design_prep.slices import (
    build_design_prep_terminal_slice_queue,
)

# ============================================================================
# Types and Constants
# ============================================================================

DESIGN_PREP_DEFERRED_PACK_LEDGER_SCHEMA_VERSION = 'di-effect.design-prep-deferred-pack-ledger.v1'
DESIGN_PREP_DEFERRED_PACK_REPORT_REF = 'var/artifacts/coordination/design_prep_deferred_packs.json'
_PACK_BY_TOP_LEVEL = {
    '.config': {
        'pack_id': 'post-lts/tooling-config-platform',
        'summary': 'future tooling, CI, and requirement topology refinements',
        'requires': (
            'post-LTS compatibility floor decision',
            'tooling topology OpenSpec',
            'generated config sync proof',
        ),
    },
    'README.md': {
        'pack_id': 'post-lts/repo-narrative',
        'summary': 'future repository narrative and positioning updates',
        'requires': (
            'accepted dual-rail operating model',
            'documentation lifecycle proof',
        ),
    },
    'docs': {
        'pack_id': 'post-lts/docs-taxonomy-and-architecture',
        'summary': 'future architecture, taxonomy, and design-prep narrative material',
        'requires': (
            'deferred design fact owner decision',
            'doc taxonomy migration plan',
            'machine-readable evidence refs',
        ),
    },
    'examples': {
        'pack_id': 'post-lts/example-portfolios',
        'summary': 'future example portfolios and target scenario walkthroughs',
        'requires': (
            'current-LTS capability contract',
            'example proof lane',
            'target execution boundary decision',
        ),
    },
    'openspec': {
        'pack_id': 'post-lts/target-capability-proposals',
        'summary': 'future target capability proposals and backend activation plans',
        'requires': (
            'post-LTS backend boundary',
            'provider execution proof lanes',
            'Python floor activation decision',
        ),
    },
    'tests': {
        'pack_id': 'post-lts/future-proof-lanes',
        'summary': 'future proof lanes for target-only behavior',
        'requires': (
            'post-LTS capability scope decision',
            'proof baseline extension',
            'target backend fixture policy',
        ),
    },
}
_PACK_TRANSITION_PRIORITY = {
    'post-lts/target-capability-proposals': 10,
    'post-lts/tooling-config-platform': 20,
    'post-lts/future-proof-lanes': 30,
    'post-lts/example-portfolios': 40,
    'post-lts/docs-taxonomy-and-architecture': 50,
    'post-lts/repo-narrative': 60,
    'post-lts/other': 90,
}
_TRANSITION_STAGE = 'python312-epoch-transition'

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_deferred_pack_ledger(
    primary_root: Path,
    *,
    design_prep_root: Path | None = None,
    resolution_policy_path: Path | None = None,
    max_paths_per_pack: int = 8,
) -> Mapping[str, object]:
    """Build one bounded ledger over deferred post-LTS design-prep packs."""
    queue = build_design_prep_terminal_slice_queue(
        primary_root,
        design_prep_root=design_prep_root,
        resolution_policy_path=resolution_policy_path,
        disposition='deferred_post_lts',
        max_paths_per_slice=-1,
        max_slices=-1,
    )
    slices = tuple(_mappings(queue.get('slices')))
    packs = _pack_rows(slices, max_paths_per_pack=max_paths_per_pack)
    recommended_pack = _recommended_pack(packs)
    return {
        'schema_version': DESIGN_PREP_DEFERRED_PACK_LEDGER_SCHEMA_VERSION,
        'primary_root': str(queue.get('primary_root') or Path(primary_root).resolve()),
        'design_prep_root': queue.get('design_prep_root') or '',
        'design_prep_branch': queue.get('design_prep_branch') or '',
        'source_slice_schema_version': queue.get('schema_version') or '',
        'source_report_ref': DESIGN_PREP_SLICE_REPORT_REF,
        'resolution_policy_ref': DESIGN_PREP_RESOLUTION_POLICY_REF,
        'entry_count': sum(_int_token(pack.get('entry_count')) for pack in packs),
        'pack_count': len(packs),
        'current_lts_actionable_count': 0,
        'current_lts_terminal': _int_token(queue.get('current_lts_actionable_count')) == 0,
        'deferred_post_lts_count': _int_token(queue.get('entry_count')),
        'pack_ids': [str(pack.get('pack_id') or '') for pack in packs],
        'recommended_pack_id': recommended_pack.get('pack_id') or '',
        'recommended_transition_candidate_id': (
            recommended_pack.get('transition_candidate_id') or ''
        ),
        'recommended_task_branch': recommended_pack.get('suggested_task_branch') or '',
        'recommended_pack': dict(recommended_pack) if recommended_pack else {},
        'packs': list(packs),
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'claims_current_support': False,
            'promotes_deferred_to_current_lts': False,
            'retains_design_prep_worktree': True,
        },
    }


def design_prep_deferred_pack_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact summary lines for one deferred pack ledger."""
    lines = [
        'schema: {}'.format(
            payload.get('schema_version') or DESIGN_PREP_DEFERRED_PACK_LEDGER_SCHEMA_VERSION
        ),
        'packs: {} entries={} current_lts_actionable={}'.format(
            payload.get('pack_count') or 0,
            payload.get('entry_count') or 0,
            payload.get('current_lts_actionable_count') or 0,
        ),
        'deferred_post_lts: {}'.format(payload.get('deferred_post_lts_count') or 0),
    ]
    if payload.get('recommended_pack_id'):
        lines.append(
            'recommended: {} candidate={} branch={}'.format(
                payload.get('recommended_pack_id') or '-',
                payload.get('recommended_transition_candidate_id') or '-',
                payload.get('recommended_task_branch') or '-',
            )
        )
    for pack in _mappings(payload.get('packs')):
        lines.append(
            '- {} rank={} entries={} top_levels={} current_lts={}'.format(
                pack.get('pack_id') or '-',
                pack.get('transition_rank') or 0,
                pack.get('entry_count') or 0,
                ','.join(_tokens(pack.get('top_levels'))) or '-',
                str(bool(pack.get('current_lts_actionable'))).lower(),
            )
        )
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _pack_rows(
    slices: Sequence[Mapping[str, object]],
    *,
    max_paths_per_pack: int,
) -> tuple[Mapping[str, object], ...]:
    grouped: dict[str, list[Mapping[str, object]]] = {}
    for row in slices:
        pack_id = _pack_definition(str(row.get('top_level') or '')).get('pack_id') or ''
        grouped.setdefault(str(pack_id), []).append(row)
    packs = []
    for pack_id in sorted(grouped):
        rows = tuple(grouped[pack_id])
        definition = _pack_definition(str(rows[0].get('top_level') or '')) if rows else {}
        paths = tuple(path for row in rows for path in _tokens(row.get('path_preview')))
        preview = _limit_paths(paths, max_paths_per_pack=max_paths_per_pack)
        transition_rank = _transition_rank(pack_id)
        transition_candidate_id = _transition_candidate_id(pack_id)
        suggested_task_branch = _suggested_task_branch(pack_id)
        packs.append(
            {
                'pack_id': pack_id,
                'summary': definition.get('summary') or '',
                'entry_count': sum(_int_token(row.get('count')) for row in rows),
                'slice_ids': [str(row.get('slice_id') or '') for row in rows],
                'top_levels': sorted({str(row.get('top_level') or '') for row in rows}),
                'requires_openspec': any(bool(row.get('requires_openspec')) for row in rows),
                'requires': list(_tokens(definition.get('requires'))),
                'prerequisite_refs': list(_tokens(definition.get('requires'))),
                'path_preview': list(preview),
                'omitted_path_count': max(0, len(paths) - len(preview)),
                'transition_rank': transition_rank,
                'transition_candidate_id': transition_candidate_id,
                'activation_stage': _TRANSITION_STAGE,
                'suggested_task_branch': suggested_task_branch,
                'evidence_refs': [
                    DESIGN_PREP_DEFERRED_PACK_REPORT_REF,
                    DESIGN_PREP_SLICE_REPORT_REF,
                    DESIGN_PREP_RESOLUTION_POLICY_REF,
                ],
                'selected_for_transition': False,
                'current_lts_actionable': False,
                'claims_current_support': False,
                'next_action': 'open {} after prerequisites close'.format(suggested_task_branch),
            }
        )
    ranked = sorted(packs, key=lambda row: (_int_token(row.get('transition_rank')), row['pack_id']))
    if ranked:
        ranked[0] = dict(ranked[0], selected_for_transition=True)
    return tuple(ranked)


def _recommended_pack(packs: Sequence[Mapping[str, object]]) -> Mapping[str, object]:
    for pack in packs:
        if bool(pack.get('selected_for_transition')):
            return pack
    return packs[0] if packs else {}


def _transition_rank(pack_id: str) -> int:
    return int(_PACK_TRANSITION_PRIORITY.get(pack_id, _PACK_TRANSITION_PRIORITY['post-lts/other']))


def _transition_candidate_id(pack_id: str) -> str:
    return 'python312-epoch/{}'.format(_pack_slug(pack_id))


def _suggested_task_branch(pack_id: str) -> str:
    return 'task/{}-transition'.format(_pack_slug(pack_id))


def _pack_slug(pack_id: str) -> str:
    return pack_id.replace('/', '-')


def _pack_definition(top_level: str) -> Mapping[str, object]:
    return _PACK_BY_TOP_LEVEL.get(
        top_level,
        {
            'pack_id': 'post-lts/other',
            'summary': 'future deferred design-prep material',
            'requires': ('explicit owner decision',),
        },
    )


def _limit_paths(paths: Sequence[str], *, max_paths_per_pack: int) -> tuple[str, ...]:
    if max_paths_per_pack < 0:
        return tuple(paths)
    return tuple(paths[:max_paths_per_pack])


def _mappings(value: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    rows = []
    for item in value:
        if isinstance(item, Mapping):
            rows.append(cast(Mapping[str, object], item))
    return tuple(rows)


def _tokens(value: object) -> tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    return (token,) if token else ()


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
    return 0
