"""Python 3.12 epoch readiness.

Responsibility: expose a machine-readable activation record for the governed Python 3.12 epoch.
Usage: import from command surfaces and execution capsules that need bounded epoch facts.
Boundary: read-only repository inspection only; no worktree, branch, OpenSpec, provider, runtime,
or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.runtime.time import utc_now_iso

# ============================================================================
# Types and Constants
# ============================================================================

PYTHON312_EPOCH_READINESS_SCHEMA_VERSION = 'di-effect.python312-epoch-readiness.v1'
PYTHON312_EPOCH_READINESS_REPORT_REF = 'var/artifacts/coordination/python312_epoch_readiness.json'
_ROOT_PYPROJECT = Path('pyproject.toml')
_RETIRED_COMPAT_POLICY = Path('.config/tooling/repo/py36_compat.toml')
_RETIRED_DI_EFFECT_COMPAT_PACKAGE = Path('packages/di-effect-compat')
_DESIGN_PREP_DEFERRED_PACK_REPORT = Path(
    'var/artifacts/coordination/design_prep_deferred_packs.json'
)
_DESIGN_PREP_SLICE_REPORT = Path('var/artifacts/coordination/design_prep_terminal_slices.json')
_DEFERRED_PACK_FALLBACK_PRIORITY = {
    'post-lts/target-capability-proposals': 10,
    'post-lts/tooling-config-platform': 20,
    'post-lts/future-proof-lanes': 30,
    'post-lts/example-portfolios': 40,
    'post-lts/docs-taxonomy-and-architecture': 50,
    'post-lts/repo-narrative': 60,
    'post-lts/other': 90,
}
_TARGET_FLOOR = (3, 12)
_TARGET_MAX = (3, 14)
_MIN_VERSION_RE = re.compile(r'>=\s*([0-9]+)\.([0-9]+)')
_LT_VERSION_RE = re.compile(r'<\s*([0-9]+)\.([0-9]+)')
_LTE_VERSION_RE = re.compile(r'<=\s*([0-9]+)\.([0-9]+)')

# ============================================================================
# Public API
# ============================================================================


def build_python312_epoch_readiness(
    root: Path,
    *,
    design_prep_artifact_root: Path | None = None,
    design_prep_deferred_packs: Mapping[str, object] | None = None,
    generated_at: str = '',
) -> Mapping[str, object]:
    """Return one read-only Python 3.12 epoch readiness payload."""
    repo_root = Path(root).resolve()
    coordination_artifact_root = (
        Path(design_prep_artifact_root).resolve()
        if design_prep_artifact_root is not None
        else repo_root
    )
    root_policy = _root_python_policy(repo_root)
    package_rows = _package_python_rows(repo_root)
    deferred_packs = (
        design_prep_deferred_packs
        if design_prep_deferred_packs is not None
        else _load_deferred_pack_report(coordination_artifact_root)
    )
    deferred_pack_payload = _mapping(deferred_packs)
    deferred_count = _int_token(deferred_pack_payload.get('deferred_post_lts_count'))
    deferred_pack_count = _int_token(deferred_pack_payload.get('pack_count'))
    recommended_pack = _recommended_deferred_pack(deferred_pack_payload)
    blockers = _activation_blockers(
        root_policy=root_policy,
        package_rows=package_rows,
        repo_root=repo_root,
    )
    terminal_evidence_closed = deferred_count == 0 and deferred_pack_count == 0
    state = _target_epoch_state(
        blockers=blockers,
        terminal_evidence_closed=terminal_evidence_closed,
    )
    return {
        'schema_version': PYTHON312_EPOCH_READINESS_SCHEMA_VERSION,
        'generated_at': generated_at or utc_now_iso(),
        'root': repo_root.as_posix(),
        'target_epoch': {
            'id': 'python-312',
            'minimum_python': '3.12',
            'maximum_python': '3.14',
            'status': state,
            'current_lts_floor': 'python-312',
        },
        'epoch_switch': {
            'status': 'completed' if state == 'active' else 'pending',
            'activation_blockers_closed': not blockers,
            'deferred_evidence_closed': terminal_evidence_closed,
            'compat_boundary_retired': not (
                (repo_root / _RETIRED_DI_EFFECT_COMPAT_PACKAGE).exists()
                or (repo_root / _RETIRED_COMPAT_POLICY).is_file()
            ),
            'post_lts_target_topology_required': state == 'active',
        },
        'root_python_policy': root_policy,
        'package_python_floors': {
            'package_count': len(package_rows),
            'packages_below_target_count': len(
                [row for row in package_rows if bool(row.get('below_target_floor'))]
            ),
            'packages_excluding_target_max_count': len(
                [row for row in package_rows if bool(row.get('excludes_target_max'))]
            ),
            'packages_at_target_count': len(
                [row for row in package_rows if bool(row.get('at_target_floor'))]
            ),
            'packages': package_rows,
        },
        'compat_boundary': {
            'package_present': (repo_root / _RETIRED_DI_EFFECT_COMPAT_PACKAGE).exists(),
            'policy_present': (repo_root / _RETIRED_COMPAT_POLICY).is_file(),
            'package_ref': _RETIRED_DI_EFFECT_COMPAT_PACKAGE.as_posix(),
            'policy_ref': _RETIRED_COMPAT_POLICY.as_posix(),
            'must_retire_for_epoch_switch': True,
        },
        'design_prep': {
            'deferred_post_lts_count': deferred_count,
            'deferred_pack_count': deferred_pack_count,
            'deferred_pack_report_ref': _DESIGN_PREP_DEFERRED_PACK_REPORT.as_posix(),
            'slice_report_ref': _DESIGN_PREP_SLICE_REPORT.as_posix(),
            'quarry_source': 'task/kernel-convergence-design-prep',
            'recommended_pack_id': recommended_pack.get('pack_id') or '',
            'recommended_transition_candidate_id': (
                recommended_pack.get('transition_candidate_id') or ''
            ),
            'recommended_task_branch': recommended_pack.get('suggested_task_branch') or '',
            'recommended_prerequisite_refs': list(
                _sequence(recommended_pack.get('prerequisite_refs'))
                or _sequence(recommended_pack.get('requires'))
            ),
            'recommended_evidence_refs': list(_sequence(recommended_pack.get('evidence_refs'))),
            'promotes_deferred_to_current_support': False,
        },
        'activation_gates': _activation_gates(
            blockers=blockers,
            deferred_count=deferred_count,
            deferred_pack_count=deferred_pack_count,
        ),
        'activation_blockers': blockers,
        'activation_criteria': _activation_criteria(),
        'validation_commands': _validation_commands(),
        'next_action': _next_action(
            state=state,
            blockers=blockers,
            recommended_pack=recommended_pack,
        ),
        'policy': {
            'read_only': True,
            'writes_artifacts': False,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'executes_providers': False,
            'claims_provider_execution': False,
            'claims_current_lts_support_for_p312': False,
        },
    }


def python312_epoch_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable Python 3.12 epoch readiness lines."""
    target = _mapping(payload.get('target_epoch'))
    root_policy = _mapping(payload.get('root_python_policy'))
    floors = _mapping(payload.get('package_python_floors'))
    design_prep = _mapping(payload.get('design_prep'))
    blockers = _sequence(payload.get('activation_blockers'))
    return (
        'schema: {}'.format(
            payload.get('schema_version') or PYTHON312_EPOCH_READINESS_SCHEMA_VERSION
        ),
        'python312_epoch: state={} root_default={} root_min={} package_below_target={} blockers={}'.format(
            target.get('status') or 'unknown',
            root_policy.get('default') or '-',
            root_policy.get('min') or '-',
            floors.get('packages_below_target_count') or 0,
            len(blockers),
        ),
        'python312_terminal_window: root_max={} package_excluding_target_max={}'.format(
            root_policy.get('max') or '-',
            floors.get('packages_excluding_target_max_count') or 0,
        ),
        'design_prep_epoch_evidence: deferred_entries={} deferred_packs={}'.format(
            design_prep.get('deferred_post_lts_count') or 0,
            design_prep.get('deferred_pack_count') or 0,
        ),
        'design_prep_epoch_candidate: pack={} candidate={} branch={}'.format(
            design_prep.get('recommended_pack_id') or '-',
            design_prep.get('recommended_transition_candidate_id') or '-',
            design_prep.get('recommended_task_branch') or '-',
        ),
        'next_action: {}'.format(_mapping(payload.get('next_action')).get('summary') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _root_python_policy(root: Path) -> Mapping[str, object]:
    payload = load_toml_mapping(root / _ROOT_PYPROJECT)
    project = _mapping(payload.get('project'))
    tool = _mapping(payload.get('tool'))
    di_effect = _mapping(tool.get('di_effect'))
    python_policy = _mapping(di_effect.get('python'))
    return {
        'requires_python': str(project.get('requires-python') or ''),
        'requires_python_floor': _version_text(_minimum_version(project.get('requires-python'))),
        'requires_python_upper_bound': _version_text(
            _maximum_inclusive_version(project.get('requires-python'))
        ),
        'min': str(python_policy.get('min') or ''),
        'max': str(python_policy.get('max') or ''),
        'default': str(python_policy.get('default') or ''),
        'default_is_python312': str(python_policy.get('default') or '') == '3.12',
        'max_is_python314': str(python_policy.get('max') or '') == '3.14',
        'declares_python312_project_floor': _version_at_least(
            _minimum_version(project.get('requires-python')),
            _TARGET_FLOOR,
        ),
        'declares_python314_project_ceiling': _version_at_least(
            _maximum_inclusive_version(project.get('requires-python')),
            _TARGET_MAX,
        ),
        'retains_retired_lts_floor': str(python_policy.get('min') or '') == '3.6',
    }


def _package_python_rows(root: Path) -> list[Mapping[str, object]]:
    rows = []
    packages_root = root / 'packages'
    if not packages_root.is_dir():
        return rows
    for package_dir in sorted(path for path in packages_root.iterdir() if path.is_dir()):
        pyproject = package_dir / 'pyproject.toml'
        if not pyproject.is_file():
            continue
        payload = load_optional_toml_mapping(pyproject)
        project = _mapping(payload.get('project'))
        requires_python = str(project.get('requires-python') or '')
        floor = _minimum_version(requires_python)
        upper_bound = _maximum_inclusive_version(requires_python)
        rows.append(
            {
                'package': package_dir.name,
                'pyproject_ref': pyproject.relative_to(root).as_posix(),
                'requires_python': requires_python,
                'floor': _version_text(floor),
                'upper_bound': _version_text(upper_bound),
                'below_target_floor': bool(floor and not _version_at_least(floor, _TARGET_FLOOR)),
                'at_target_floor': _version_at_least(floor, _TARGET_FLOOR),
                'excludes_target_max': bool(
                    upper_bound and not _version_at_least(upper_bound, _TARGET_MAX)
                ),
            }
        )
    return rows


def _load_deferred_pack_report(root: Path) -> Mapping[str, object]:
    for rel_path in (_DESIGN_PREP_DEFERRED_PACK_REPORT, _DESIGN_PREP_SLICE_REPORT):
        path = root / rel_path
        if path.is_file():
            try:
                return load_json_mapping(path)
            except (OSError, ValueError, TypeError):
                return {}
    return {}


def _activation_blockers(
    *,
    root_policy: Mapping[str, object],
    package_rows: Sequence[Mapping[str, object]],
    repo_root: Path,
) -> list[Mapping[str, object]]:
    blockers = []
    if not bool(root_policy.get('default_is_python312')):
        blockers.append(
            {
                'gate': 'root-default-python',
                'reason': 'root default interpreter is not Python 3.12',
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
    if not bool(root_policy.get('declares_python312_project_floor')):
        blockers.append(
            {
                'gate': 'root-project-floor',
                'reason': 'root project requires-python does not declare a Python 3.12 floor',
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
    if not bool(root_policy.get('max_is_python314')) or not bool(
        root_policy.get('declares_python314_project_ceiling')
    ):
        blockers.append(
            {
                'gate': 'root-project-upper-bound',
                'reason': 'root project policy does not include Python 3.14',
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
    below_target = [row for row in package_rows if bool(row.get('below_target_floor'))]
    if below_target:
        blockers.append(
            {
                'gate': 'package-runtime-floors',
                'reason': 'package runtime floors still include pre-3.12 support',
                'count': len(below_target),
                'evidence_ref': 'packages/*/pyproject.toml',
            }
        )
    excludes_target_max = [row for row in package_rows if bool(row.get('excludes_target_max'))]
    if excludes_target_max:
        blockers.append(
            {
                'gate': 'package-runtime-upper-bounds',
                'reason': 'package runtime upper bounds exclude Python 3.14',
                'count': len(excludes_target_max),
                'evidence_refs': [
                    str(row.get('pyproject_ref') or '')
                    for row in excludes_target_max
                    if row.get('pyproject_ref')
                ],
            }
        )
    if (repo_root / _RETIRED_DI_EFFECT_COMPAT_PACKAGE).exists() or (
        repo_root / _RETIRED_COMPAT_POLICY
    ).is_file():
        blockers.append(
            {
                'gate': 'retired-compat-boundary',
                'reason': 'retired compatibility boundary is still active',
                'evidence_refs': [
                    _RETIRED_DI_EFFECT_COMPAT_PACKAGE.as_posix(),
                    _RETIRED_COMPAT_POLICY.as_posix(),
                ],
            }
        )
    return blockers


def _target_epoch_state(
    *,
    blockers: Sequence[Mapping[str, object]],
    terminal_evidence_closed: bool,
) -> str:
    if blockers:
        return 'activation-required'
    if terminal_evidence_closed:
        return 'active'
    return 'ready-for-epoch-switch'


def _activation_gates(
    *,
    blockers: Sequence[Mapping[str, object]],
    deferred_count: int,
    deferred_pack_count: int,
) -> list[Mapping[str, object]]:
    blocker_gates = {str(row.get('gate') or '') for row in blockers}
    return [
        {
            'gate': 'root-python312-default',
            'status': 'blocked' if 'root-default-python' in blocker_gates else 'passed',
        },
        {
            'gate': 'package-floor-switch',
            'status': 'blocked' if 'package-runtime-floors' in blocker_gates else 'passed',
        },
        {
            'gate': 'package-upper-bound-window',
            'status': 'blocked' if 'package-runtime-upper-bounds' in blocker_gates else 'passed',
        },
        {
            'gate': 'compat-boundary-retirement',
            'status': 'blocked' if 'retired-compat-boundary' in blocker_gates else 'passed',
        },
        {
            'gate': 'design-prep-deferred-evidence',
            'status': 'present' if deferred_count > 0 or deferred_pack_count > 0 else 'cleared',
        },
        {
            'gate': 'provider-execution',
            'status': 'deferred',
        },
        {
            'gate': 'rust-hot-path-runtime',
            'status': 'boundary-required',
        },
    ]


def _activation_criteria() -> tuple[str, ...]:
    return (
        'accepted OpenSpec epoch change with package floor and compatibility removal scope',
        'Python 3.12 test and policy failure ledger recorded before destructive edits',
        'package requires-python floors switched through tracked owner changes',
        'package requires-python upper bounds include the active Python 3.14 maximum',
        'retired compatibility boundary removed without forwarding or deprecated wrappers',
        'design-prep deferred evidence promoted only through epoch-gated owner tasks',
        'Rust hot-path runtime boundary defined before becoming a required execution substrate',
        'provider and target backend execution remain deferred until adapter proofs close',
    )


def _validation_commands() -> tuple[str, ...]:
    return (
        './di-effect repo epoch python312-readiness --output summary',
        './di-effect repo epoch python312-readiness --output json',
        './di-effect repo task-branch design-prep-deferred-packs',
        './di-effect test run --fast tests/unit/di_effect_governance/test_python312_epoch.py',
    )


def _next_action(
    *,
    state: str,
    blockers: Sequence[Mapping[str, object]],
    recommended_pack: Mapping[str, object],
) -> Mapping[str, object]:
    if state == 'active':
        return {
            'kind': 'open-post-lts-target-topology',
            'summary': (
                'Python 3.12 epoch is active; open governed post-LTS target topology '
                'and Rust boundary work before provider execution'
            ),
            'autocontinue_allowed': True,
            'requires_human': False,
            'evidence_refs': [
                _ROOT_PYPROJECT.as_posix(),
                _DESIGN_PREP_DEFERRED_PACK_REPORT.as_posix(),
                _DESIGN_PREP_SLICE_REPORT.as_posix(),
            ],
            'deferred_post_lts_count': 0,
            'claims_provider_execution': False,
            'claims_rust_hot_path_runtime': False,
        }
    if state == 'ready-for-epoch-switch':
        if recommended_pack:
            return {
                'kind': 'open-python312-epoch-transition',
                'summary': 'open post-LTS transition pack {} via {}'.format(
                    recommended_pack.get('pack_id') or 'deferred pack',
                    recommended_pack.get('suggested_task_branch') or 'task branch',
                ),
                'autocontinue_allowed': True,
                'requires_human': False,
                'selected_pack_id': recommended_pack.get('pack_id') or '',
                'transition_candidate_id': recommended_pack.get('transition_candidate_id') or '',
                'suggested_task_branch': recommended_pack.get('suggested_task_branch') or '',
                'prerequisite_refs': list(
                    _sequence(recommended_pack.get('prerequisite_refs'))
                    or _sequence(recommended_pack.get('requires'))
                ),
                'evidence_refs': list(_sequence(recommended_pack.get('evidence_refs'))),
            }
        return {
            'kind': 'switch-python312-epoch',
            'summary': 'run the governed Python 3.12 epoch switch and retire compatibility residue',
            'autocontinue_allowed': True,
            'requires_human': False,
        }
    first_blocker = blockers[0] if blockers else {}
    return {
        'kind': 'open-python312-epoch-transition',
        'summary': 'open a governed Python 3.12 epoch transition and close blocker gate {}'.format(
            first_blocker.get('gate') or 'unknown'
        ),
        'autocontinue_allowed': True,
        'requires_human': False,
        'selected_pack_id': recommended_pack.get('pack_id') or '',
        'transition_candidate_id': recommended_pack.get('transition_candidate_id') or '',
        'suggested_task_branch': recommended_pack.get('suggested_task_branch') or '',
    }


def _recommended_deferred_pack(payload: Mapping[str, object]) -> Mapping[str, object]:
    recommended = _mapping(payload.get('recommended_pack'))
    if recommended:
        return _complete_deferred_pack_candidate(recommended)
    recommended_pack_id = str(payload.get('recommended_pack_id') or '').strip()
    packs = [_mapping(row) for row in _sequence(payload.get('packs'))]
    if recommended_pack_id:
        for pack in packs:
            if pack.get('pack_id') == recommended_pack_id:
                return _complete_deferred_pack_candidate(pack)
        return _complete_deferred_pack_candidate(
            {
                'pack_id': recommended_pack_id,
                'transition_candidate_id': (
                    payload.get('recommended_transition_candidate_id') or ''
                ),
                'suggested_task_branch': payload.get('recommended_task_branch') or '',
            }
        )
    for pack in packs:
        if bool(pack.get('selected_for_transition')):
            return _complete_deferred_pack_candidate(pack)
    ranked = sorted(
        packs,
        key=lambda pack: (
            _int_token(pack.get('transition_rank')) or _fallback_transition_rank(pack),
            str(pack.get('pack_id') or ''),
        ),
    )
    return _complete_deferred_pack_candidate(ranked[0]) if ranked else {}


def _complete_deferred_pack_candidate(pack: Mapping[str, object]) -> Mapping[str, object]:
    pack_id = str(pack.get('pack_id') or '').strip()
    if not pack_id:
        return {}
    transition_candidate_id = str(pack.get('transition_candidate_id') or '').strip()
    suggested_task_branch = str(pack.get('suggested_task_branch') or '').strip()
    prerequisite_refs = _sequence(pack.get('prerequisite_refs')) or _sequence(pack.get('requires'))
    evidence_refs = _sequence(pack.get('evidence_refs')) or (
        _DESIGN_PREP_DEFERRED_PACK_REPORT.as_posix(),
        _DESIGN_PREP_SLICE_REPORT.as_posix(),
    )
    return dict(
        pack,
        transition_candidate_id=transition_candidate_id or f'python312-epoch/{_pack_slug(pack_id)}',
        suggested_task_branch=suggested_task_branch or f'task/{_pack_slug(pack_id)}-transition',
        prerequisite_refs=list(prerequisite_refs),
        evidence_refs=list(evidence_refs),
        selected_for_transition=True,
    )


def _fallback_transition_rank(pack: Mapping[str, object]) -> int:
    pack_id = str(pack.get('pack_id') or '').strip()
    return int(
        _DEFERRED_PACK_FALLBACK_PRIORITY.get(
            pack_id,
            _DEFERRED_PACK_FALLBACK_PRIORITY['post-lts/other'],
        )
    )


def _pack_slug(pack_id: str) -> str:
    return pack_id.replace('/', '-')


def _minimum_version(value: object) -> tuple[int, int]:
    text = str(value or '')
    match = _MIN_VERSION_RE.search(text)
    if not match:
        return (0, 0)
    return (int(match.group(1)), int(match.group(2)))


def _maximum_inclusive_version(value: object) -> tuple[int, int]:
    text = str(value or '')
    lte_match = _LTE_VERSION_RE.search(text)
    if lte_match:
        return int(lte_match.group(1)), int(lte_match.group(2))
    lt_match = _LT_VERSION_RE.search(text)
    if not lt_match:
        return (0, 0)
    major, minor = int(lt_match.group(1)), int(lt_match.group(2))
    if minor == 0:
        return major - 1, 99
    return major, minor - 1


def _version_at_least(value: tuple[int, int], target: tuple[int, int]) -> bool:
    return value >= target


def _version_text(value: tuple[int, int]) -> str:
    return f'{value[0]}.{value[1]}' if value != (0, 0) else ''


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return cast('Sequence[object]', value)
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
    return 0
