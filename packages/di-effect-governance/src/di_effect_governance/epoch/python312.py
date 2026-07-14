"""Python 3.12 epoch readiness.

Responsibility: expose a machine-readable activation record for the governed Python 3.12 epoch.
Usage: import from command surfaces and execution capsules that need bounded epoch facts.
Boundary: read-only repository inspection only; no worktree, branch, OpenSpec, provider, or runtime
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.runtime.time import utc_now_iso

# ============================================================================
# Types and Constants
# ============================================================================

PYTHON312_EPOCH_READINESS_SCHEMA_VERSION = 'di-effect.python312-epoch-readiness.v1'
PYTHON312_EPOCH_READINESS_REPORT_REF = 'var/artifacts/coordination/python312_epoch_readiness.json'
_ROOT_PYPROJECT = Path('pyproject.toml')
_TARGET_FLOOR = (3, 12)
_TARGET_MAX = (3, 14)
_MIN_VERSION_RE = re.compile(r'>=\s*([0-9]+)\.([0-9]+)')
_BARE_VERSION_RE = re.compile(r'^\s*([0-9]+)\.([0-9]+)\s*$')
_LT_VERSION_RE = re.compile(r'<\s*([0-9]+)\.([0-9]+)')
_LTE_VERSION_RE = re.compile(r'<=\s*([0-9]+)\.([0-9]+)')

# ============================================================================
# Public API
# ============================================================================


def build_python312_epoch_readiness(
    root: Path,
    *,
    generated_at: str = '',
) -> Mapping[str, object]:
    """Return one read-only Python 3.12 epoch readiness payload."""
    repo_root = Path(root).resolve()
    root_policy = _root_python_policy(repo_root)
    package_rows = _package_python_rows(repo_root)
    blockers = _activation_blockers(
        root_policy=root_policy,
        package_rows=package_rows,
    )
    state = _target_epoch_state(blockers=blockers)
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
            'post_lts_target_topology_required': state == 'active',
        },
        'root_python_policy': root_policy,
        'package_python_floors': {
            'package_count': len(package_rows),
            'packages_below_target_count': len(
                [row for row in package_rows if bool(row.get('below_target_floor'))]
            ),
            'packages_with_upper_bound_count': len(
                [row for row in package_rows if bool(row.get('has_upper_bound'))]
            ),
            'packages_at_target_count': len(
                [row for row in package_rows if bool(row.get('at_target_floor'))]
            ),
            'packages': package_rows,
        },
        'activation_gates': _activation_gates(blockers=blockers),
        'activation_blockers': blockers,
        'activation_criteria': _activation_criteria(),
        'validation_commands': _validation_commands(),
        'next_action': _next_action(
            state=state,
            blockers=blockers,
        ),
        'policy': {
            'read_only': True,
            'writes_artifacts': False,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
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
        'python312_metadata_boundary: root_upper_bound={} package_with_upper_bound={}'.format(
            root_policy.get('requires_python_upper_bound') or '-',
            floors.get('packages_with_upper_bound_count') or 0,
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
        'has_requires_python_upper_bound': _has_upper_bound(project.get('requires-python')),
        'root_min_below_target': not _version_at_least(
            _minimum_version(str(python_policy.get('min') or '')),
            _TARGET_FLOOR,
        ),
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
                'has_upper_bound': _has_upper_bound(requires_python),
            }
        )
    return rows


def _activation_blockers(
    *,
    root_policy: Mapping[str, object],
    package_rows: Sequence[Mapping[str, object]],
) -> list[Mapping[str, object]]:
    blockers = []
    if bool(root_policy.get('root_min_below_target')):
        blockers.append(
            {
                'gate': 'root-runtime-window',
                'reason': 'root runtime policy still admits a removed runtime minimum',
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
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
    if not bool(root_policy.get('max_is_python314')):
        blockers.append(
            {
                'gate': 'root-validation-maximum',
                'reason': (
                    'root project policy does not declare Python 3.14 as the validation maximum'
                ),
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
    if bool(root_policy.get('has_requires_python_upper_bound')):
        blockers.append(
            {
                'gate': 'root-metadata-upper-bound',
                'reason': 'root requires-python metadata contains an upper bound',
                'evidence_ref': _ROOT_PYPROJECT.as_posix(),
            }
        )
    below_target = [row for row in package_rows if bool(row.get('below_target_floor'))]
    if below_target:
        blockers.append(
            {
                'gate': 'package-runtime-floors',
                'reason': 'package runtime floors still include removed runtime support',
                'count': len(below_target),
                'evidence_ref': 'packages/*/pyproject.toml',
            }
        )
    packages_with_upper_bound = [row for row in package_rows if bool(row.get('has_upper_bound'))]
    if packages_with_upper_bound:
        blockers.append(
            {
                'gate': 'package-metadata-upper-bounds',
                'reason': 'package requires-python metadata contains an upper bound',
                'count': len(packages_with_upper_bound),
                'evidence_refs': [
                    str(row.get('pyproject_ref') or '')
                    for row in packages_with_upper_bound
                    if row.get('pyproject_ref')
                ],
            }
        )
    return blockers


def _target_epoch_state(*, blockers: Sequence[Mapping[str, object]]) -> str:
    if blockers:
        return 'activation-required'
    return 'active'


def _activation_gates(*, blockers: Sequence[Mapping[str, object]]) -> list[Mapping[str, object]]:
    blocker_gates = {str(row.get('gate') or '') for row in blockers}
    return [
        {
            'gate': 'root-python312-default',
            'status': 'blocked' if 'root-default-python' in blocker_gates else 'passed',
        },
        {
            'gate': 'root-runtime-window',
            'status': 'blocked' if 'root-runtime-window' in blocker_gates else 'passed',
        },
        {
            'gate': 'package-floor-switch',
            'status': 'blocked' if 'package-runtime-floors' in blocker_gates else 'passed',
        },
        {
            'gate': 'package-metadata-upper-bounds',
            'status': 'blocked' if 'package-metadata-upper-bounds' in blocker_gates else 'passed',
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
        'accepted OpenSpec epoch change with root and package runtime-window scope',
        'Python 3.12 test and policy failure ledger recorded before destructive edits',
        'root runtime policy minimum switched through tracked owner changes',
        'package requires-python floors switched through tracked owner changes',
        'root and package requires-python declarations carry no upper bound',
        'canonical runtime imports have no forwarding or deprecated wrappers',
        'Rust hot-path runtime boundary defined before becoming a required execution substrate',
        'provider and target backend execution remain deferred until adapter proofs close',
    )


def _validation_commands() -> tuple[str, ...]:
    return (
        './di-effect repo epoch python312-readiness --output summary',
        './di-effect repo epoch python312-readiness --output json',
        './di-effect test run --fast tests/unit/di_effect_governance/test_python312_epoch.py',
    )


def _next_action(
    *,
    state: str,
    blockers: Sequence[Mapping[str, object]],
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
            'evidence_refs': [_ROOT_PYPROJECT.as_posix()],
            'claims_provider_execution': False,
            'claims_rust_hot_path_runtime': False,
        }
    first_blocker = blockers[0] if blockers else {}
    return {
        'kind': 'open-python312-epoch-transition',
        'summary': 'open a governed Python 3.12 epoch transition and close blocker gate {}'.format(
            first_blocker.get('gate') or 'unknown'
        ),
        'autocontinue_allowed': True,
        'requires_human': False,
        'selected_pack_id': '',
        'transition_candidate_id': '',
        'suggested_task_branch': '',
    }


def _minimum_version(value: object) -> tuple[int, int]:
    text = str(value or '')
    match = _MIN_VERSION_RE.search(text)
    if match:
        return (int(match.group(1)), int(match.group(2)))
    bare_match = _BARE_VERSION_RE.match(text)
    if bare_match:
        return int(bare_match.group(1)), int(bare_match.group(2))
    return (0, 0)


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


def _has_upper_bound(value: object) -> bool:
    """Return whether a PEP 440 specifier string declares an upper bound."""
    text = str(value or '')
    return _LT_VERSION_RE.search(text) is not None or _LTE_VERSION_RE.search(text) is not None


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
