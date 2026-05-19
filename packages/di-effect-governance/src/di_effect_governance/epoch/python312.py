"""Python 3.12 epoch readiness.

Responsibility: expose a machine-readable activation record for moving the repository floor from
the current py36+ compatibility line to a governed Python 3.12 epoch.
Usage: import from command surfaces and execution capsules that need bounded epoch facts.
Boundary: read-only repository inspection only; no worktree, branch, OpenSpec, provider, runtime,
or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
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
_PY36_COMPAT_POLICY = Path('.config/tooling/repo/py36_compat.toml')
_DI_EFFECT_COMPAT_PACKAGE = Path('packages/di-effect-compat')
_DESIGN_PREP_DEFERRED_PACK_REPORT = Path(
    'var/artifacts/coordination/design_prep_deferred_packs.json'
)
_DESIGN_PREP_SLICE_REPORT = Path('var/artifacts/coordination/design_prep_terminal_slices.json')
_TARGET_FLOOR = (3, 12)
_VERSION_RE = re.compile(r'>=\s*([0-9]+)\.([0-9]+)')

# ============================================================================
# Public API
# ============================================================================


def build_python312_epoch_readiness(
    root: Path,
    *,
    design_prep_artifact_root: Optional[Path] = None,
    design_prep_deferred_packs: Optional[Mapping[str, object]] = None,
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
    deferred_count = _int_token(_mapping(deferred_packs).get('deferred_post_lts_count'))
    deferred_pack_count = _int_token(_mapping(deferred_packs).get('pack_count'))
    blockers = _activation_blockers(
        root_policy=root_policy,
        package_rows=package_rows,
        repo_root=repo_root,
    )
    state = 'activation-required' if blockers else 'ready-for-epoch-switch'
    return {
        'schema_version': PYTHON312_EPOCH_READINESS_SCHEMA_VERSION,
        'generated_at': generated_at or utc_now_iso(),
        'root': repo_root.as_posix(),
        'target_epoch': {
            'id': 'python-312',
            'minimum_python': '3.12',
            'status': state,
            'current_lts_floor': 'py36+',
        },
        'root_python_policy': root_policy,
        'package_python_floors': {
            'package_count': len(package_rows),
            'packages_below_target_count': len(
                [row for row in package_rows if bool(row.get('below_target_floor'))]
            ),
            'packages_at_target_count': len(
                [row for row in package_rows if bool(row.get('at_target_floor'))]
            ),
            'packages': package_rows,
        },
        'compat_boundary': {
            'package_present': (repo_root / _DI_EFFECT_COMPAT_PACKAGE).exists(),
            'policy_present': (repo_root / _PY36_COMPAT_POLICY).is_file(),
            'package_ref': _DI_EFFECT_COMPAT_PACKAGE.as_posix(),
            'policy_ref': _PY36_COMPAT_POLICY.as_posix(),
            'must_retire_for_epoch_switch': True,
        },
        'design_prep': {
            'deferred_post_lts_count': deferred_count,
            'deferred_pack_count': deferred_pack_count,
            'deferred_pack_report_ref': _DESIGN_PREP_DEFERRED_PACK_REPORT.as_posix(),
            'slice_report_ref': _DESIGN_PREP_SLICE_REPORT.as_posix(),
            'quarry_source': 'task/kernel-convergence-design-prep',
            'promotes_deferred_to_current_support': False,
        },
        'activation_gates': _activation_gates(
            blockers=blockers,
            deferred_count=deferred_count,
        ),
        'activation_blockers': blockers,
        'activation_criteria': _activation_criteria(),
        'validation_commands': _validation_commands(),
        'next_action': _next_action(state=state, blockers=blockers),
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


def python312_epoch_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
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
        'design_prep_epoch_evidence: deferred_entries={} deferred_packs={}'.format(
            design_prep.get('deferred_post_lts_count') or 0,
            design_prep.get('deferred_pack_count') or 0,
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
        'min': str(python_policy.get('min') or ''),
        'max': str(python_policy.get('max') or ''),
        'default': str(python_policy.get('default') or ''),
        'default_is_python312': str(python_policy.get('default') or '') == '3.12',
        'declares_python312_project_floor': _version_at_least(
            _minimum_version(project.get('requires-python')),
            _TARGET_FLOOR,
        ),
        'retains_py36_lts_floor': str(python_policy.get('min') or '') == '3.6',
    }


def _package_python_rows(root: Path) -> List[Mapping[str, object]]:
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
        rows.append(
            {
                'package': package_dir.name,
                'pyproject_ref': pyproject.relative_to(root).as_posix(),
                'requires_python': requires_python,
                'floor': _version_text(floor),
                'below_target_floor': bool(floor and not _version_at_least(floor, _TARGET_FLOOR)),
                'at_target_floor': _version_at_least(floor, _TARGET_FLOOR),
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
) -> List[Mapping[str, object]]:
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
    if (repo_root / _DI_EFFECT_COMPAT_PACKAGE).exists() or (
        repo_root / _PY36_COMPAT_POLICY
    ).is_file():
        blockers.append(
            {
                'gate': 'py36-compat-boundary',
                'reason': 'py36 compatibility boundary is still active',
                'evidence_refs': [
                    _DI_EFFECT_COMPAT_PACKAGE.as_posix(),
                    _PY36_COMPAT_POLICY.as_posix(),
                ],
            }
        )
    return blockers


def _activation_gates(
    *,
    blockers: Sequence[Mapping[str, object]],
    deferred_count: int,
) -> List[Mapping[str, object]]:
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
            'gate': 'compat-boundary-retirement',
            'status': 'blocked' if 'py36-compat-boundary' in blocker_gates else 'passed',
        },
        {
            'gate': 'design-prep-deferred-evidence',
            'status': 'present' if deferred_count > 0 else 'missing',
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


def _activation_criteria() -> Tuple[str, ...]:
    return (
        'accepted OpenSpec epoch change with package floor and compatibility removal scope',
        'Python 3.12 test and policy failure ledger recorded before destructive edits',
        'package requires-python floors switched through tracked owner changes',
        'py36 compatibility boundary retired without forwarding or deprecated wrappers',
        'design-prep deferred evidence promoted only through epoch-gated owner tasks',
        'Rust hot-path runtime boundary defined before becoming a required execution substrate',
        'provider and target backend execution remain deferred until adapter proofs close',
    )


def _validation_commands() -> Tuple[str, ...]:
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
) -> Mapping[str, object]:
    if state == 'ready-for-epoch-switch':
        return {
            'kind': 'switch-python312-epoch',
            'summary': 'run the governed Python 3.12 epoch switch and retire py36 compatibility',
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
    }


def _minimum_version(value: object) -> Tuple[int, int]:
    text = str(value or '')
    match = _VERSION_RE.search(text)
    if not match:
        return (0, 0)
    return (int(match.group(1)), int(match.group(2)))


def _version_at_least(value: Tuple[int, int], target: Tuple[int, int]) -> bool:
    return value >= target


def _version_text(value: Tuple[int, int]) -> str:
    return '{}.{}'.format(value[0], value[1]) if value != (0, 0) else ''


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return cast(Sequence[object], value)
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
