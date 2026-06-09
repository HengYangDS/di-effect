"""CI runtime policy validation.

Responsibility: prove CI runtime decisions from existing repository policy owners.
Usage: import from check CLIs and focused CI policy tests.
Boundary: read-only policy and YAML projection inspection.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from typing import Protocol
from typing import cast

import yaml

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.python.policy import parse_python_major_minor
from di_effect_tooling.python.policy import require_python_config_value
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_DIRS
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_FILES
from di_effect_tooling.repo.config.layout_policy import CI_FORBIDDEN_PATHS
from di_effect_tooling.repo.config.layout_policy import CI_REQUIRED_FILES
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_MODE,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    collect_pydantic_optional_boundary_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_ACTIVE_ADAPTER,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_ACTIVE_FRAMEWORK,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_CANDIDATE_FRAMEWORK,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_CANDIDATE_STATUS,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_MIGRATION_REQUIRES,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_PILOT_FRAMEWORK,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_PILOT_STATUS,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    collect_cli_framework_migration_proof_gate_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_optional_pydantic import (
    check_hosted_optional_pydantic_smoke_surfaces,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    load_python_portability_runtime_policy,
)

# ============================================================================
# Types and Constants
# ============================================================================

type YamlMap = dict[str, Any]


class _PythonRuntimeAuthorityProtocol(Protocol):
    floor: str
    default: str
    portability_lanes: tuple[str, ...]
    tool_targets: tuple[str, ...]


CHECK_TITLE = 'CI runtime policy'
CHECK_HINT = (
    'derive CI runtime decisions from pyproject, config-layout, optional-dependencies, '
    'and CLI-framework policy owners'
)
_HOSTED_GITLAB_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
)
_HOSTED_GITHUB_SURFACES = (
    Path('.config/ci/templates/hosted/github-actions.yml'),
    Path('.github/workflows/ci.yml'),
)
_HOSTED_CI_REQUIRED_TOKEN_SURFACES = _HOSTED_GITHUB_SURFACES + _HOSTED_GITLAB_SURFACES
_LOCAL_GITHUB_FAST_SURFACE = Path('.config/ci/emulators/act.yml')
_LOCAL_GITHUB_MATRIX_SURFACE = Path('.config/ci/emulators/act.matrix.yml')
_LOCAL_GITLAB_FAST_SURFACE = Path('.config/ci/emulators/gitlab.yml')
_LOCAL_GITLAB_MATRIX_SURFACE = Path('.config/ci/emulators/gitlab.matrix.yml')
_CI_TEMPLATE_CONSISTENCY_POLICY_PATH = Path('.config/tooling/repo/ci_template_consistency.toml')
_PYTHON_AUTHORITY_SURFACE = Path('.config/tooling/repo/python_portability_authority.toml')
_REQUIRED_CI_ROLE_DIRS = frozenset({'emulators', 'policies', 'scripts', 'templates'})
_CI_REQUIRED_ROLE_PATH_PARTS = 4
_PYTHON_RUNTIME_CHECK = 'sh .config/ci/scripts/check_python_runtime.sh'
_MATRIX_RUNTIME_CHECK = (
    'DI_EFFECT_CI_PYTHON_MATRIX=1 PYTHON_VERSION="${{ matrix.python-version }}" '
    + _PYTHON_RUNTIME_CHECK
)
_ACTIVE_RUNTIME_GUIDANCE_GLOBS = (
    'AGENTS.md',
    'README.md',
    'CONTRIBUTING.md',
    '.aiassistant/rules/*.md',
    'rules/**/*.md',
    'docs/decisions/adr/accepted/*.md',
    'docs/adr/accepted/*.md',
    'docs/guides/**/*.md',
    'docs/planning/ecosystem/*.md',
    '.config/ci/README.md',
)
_OBSOLETE_RUNTIME_GUIDANCE_MARKERS = (
    'CI matrix SSOT',
    'CI matrix is SSOT',
    'Python matrix SSOT',
    '# Python 3.7+',
    'Requires Python 3.7+',
)
_ACCEPTED_ADR_COMPATIBILITY_MARKER = '- **Compatibility**: Python 3.12'

# ============================================================================
# Public API
# ============================================================================


def collect_ci_runtime_policy_issues(root: Path) -> list[str]:
    """Collect CI runtime policy issues for one repository root."""
    issues: list[str] = []
    python_policy = load_python_config(root)
    runtime_authority = load_python_portability_runtime_policy(root)
    default_python = runtime_authority.default
    portability_lanes = runtime_authority.portability_lanes

    _check_python_policy(issues, python_policy, runtime_authority=runtime_authority)
    _check_ci_layout_policy(issues, root)
    _check_pydantic_policy(issues, root)
    _check_cli_framework_policy(issues)
    _check_hosted_ci_required_tokens(issues, root)
    _check_hosted_gitlab_surfaces(issues, root, default_python, portability_lanes)
    _check_hosted_github_surfaces(issues, root, default_python, portability_lanes)
    check_hosted_optional_pydantic_smoke_surfaces(
        issues,
        root,
        gitlab_surfaces=_HOSTED_GITLAB_SURFACES,
        github_surfaces=_HOSTED_GITHUB_SURFACES,
    )
    _check_local_emulator_surfaces(issues, root, default_python, portability_lanes)
    _check_active_runtime_guidance_surfaces(issues, root)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _check_python_policy(
    issues: list[str],
    python_policy: Mapping[str, str],
    *,
    runtime_authority: _PythonRuntimeAuthorityProtocol,
) -> None:
    minimum = require_python_config_value(python_policy, key='min')
    maximum = require_python_config_value(python_policy, key='max')
    default = require_python_config_value(python_policy, key='default')
    floor = runtime_authority.floor
    authority_default = runtime_authority.default
    portability_lanes = runtime_authority.portability_lanes
    tool_targets = runtime_authority.tool_targets
    min_version = parse_python_major_minor(minimum, label='tool.di_effect.python.min')
    max_version = parse_python_major_minor(maximum, label='tool.di_effect.python.max')
    default_version = parse_python_major_minor(default, label='tool.di_effect.python.default')
    if not min_version <= default_version <= max_version:
        issues.append('pyproject.toml: tool.di_effect.python.default must be inside min/max range')
    if minimum != floor:
        issues.append(
            'pyproject.toml: tool.di_effect.python.min must match '
            '.config/tooling/repo/python_portability_authority.toml runtime.floor'
        )
    if default != authority_default:
        issues.append(
            'pyproject.toml: tool.di_effect.python.default must match '
            '.config/tooling/repo/python_portability_authority.toml runtime.default'
        )
    if maximum != portability_lanes[-1]:
        issues.append(
            'pyproject.toml: tool.di_effect.python.max must match the highest '
            '.config/tooling/repo/python_portability_authority.toml runtime.portability_lanes entry'
        )
    for key in tool_targets:
        value = require_python_config_value(python_policy, key=str(key))
        if value != floor:
            issues.append(
                f'pyproject.toml: tool.di_effect.python.{key} must match '
                '.config/tooling/repo/python_portability_authority.toml runtime.floor'
            )


def _check_ci_layout_policy(issues: list[str], root: Path) -> None:
    if tuple(CI_ALLOWED_FILES) != ('README.md',):
        issues.append('.config/tooling/repo/config_layout.toml: ci.allowed_files must be README.md')
    missing_roles = sorted(_REQUIRED_CI_ROLE_DIRS - set(CI_ALLOWED_DIRS))
    if missing_roles:
        issues.append(
            '.config/tooling/repo/config_layout.toml: ci.allowed_dirs missing roles: '
            + ', '.join(missing_roles)
        )
    for rel_path in CI_REQUIRED_FILES:
        path = Path(rel_path)
        if path.parts[:2] != ('.config', 'ci'):
            issues.append(f'{rel_path}: ci required path must live under .config/ci')
            continue
        if rel_path != '.config/ci/README.md' and len(path.parts) < _CI_REQUIRED_ROLE_PATH_PARTS:
            issues.append(f'{rel_path}: ci required path must live under a role directory')
        if not (root / path).exists():
            issues.append(f'{rel_path}: ci required path is missing')
    for rel_path in CI_FORBIDDEN_PATHS:
        path = Path(rel_path)
        if path.parts[:2] != ('.config', 'ci'):
            issues.append(f'{rel_path}: ci forbidden path must live under .config/ci')
        if (root / path).exists():
            issues.append(f'{rel_path}: retired flat CI path exists')


def _check_pydantic_policy(issues: list[str], root: Path) -> None:
    expected = {
        'mode': OPTIONAL_DEPENDENCIES_PYDANTIC_MODE,
        'owner_package': OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE,
        'extra': OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA,
        'runtime_family': OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY,
        'required_validator': OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR,
    }
    if expected != {
        'mode': 'optional-runtime-present-validation',
        'owner_package': 'di-effect-stdlib',
        'extra': 'pydantic',
        'runtime_family': 'pydantic',
        'required_validator': 'model_validate',
    }:
        issues.append(
            '.config/tooling/repo/optional_dependencies.toml: pydantic policy must stay '
            'optional, Pydantic >=2 floor-gated, and model_validate based until promotion proof exists'
        )
    required_fragments = ('live core invariant', 'import-baseline proof', 'benchmark')
    promotion_text = '\n'.join(OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES)
    issues.extend(
        '.config/tooling/repo/optional_dependencies.toml: '
        f'pydantic promotion gate missing {fragment!r}'
        for fragment in required_fragments
        if fragment not in promotion_text
    )
    issues.extend(collect_pydantic_optional_boundary_issues(root))


def _check_cli_framework_policy(issues: list[str]) -> None:
    if CLI_FRAMEWORK_ACTIVE_FRAMEWORK != 'typer':
        issues.append('.config/tooling/repo/cli_framework.toml: active framework must be typer')
    if CLI_FRAMEWORK_ACTIVE_ADAPTER != 'di_effect_tooling.cli.runtime.entrypoint':
        issues.append(
            '.config/tooling/repo/cli_framework.toml: active adapter must be the shared '
            'entrypoint adapter'
        )
    if CLI_FRAMEWORK_CANDIDATE_FRAMEWORK != 'cyclopts':
        issues.append(
            '.config/tooling/repo/cli_framework.toml: candidate framework must remain cyclopts'
        )
    if CLI_FRAMEWORK_CANDIDATE_STATUS != 'global-replacement-benchmark-required':
        issues.append(
            '.config/tooling/repo/cli_framework.toml: cyclopts candidate status must remain '
            'global-replacement-benchmark-required'
        )
    if CLI_FRAMEWORK_PILOT_FRAMEWORK != 'cyclopts':
        issues.append(
            '.config/tooling/repo/cli_framework.toml: pilot framework must remain cyclopts'
        )
    if CLI_FRAMEWORK_PILOT_STATUS != 'leaf-command-active':
        issues.append(
            '.config/tooling/repo/cli_framework.toml: cyclopts pilot status must remain '
            'leaf-command-active'
        )
    if 'repo.branch.promotion-policy' not in CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS:
        issues.append(
            '.config/tooling/repo/cli_framework.toml: cyclopts pilot commands must include '
            'repo.branch.promotion-policy'
        )
    required_fragments = ('inventory parity', 'help', 'benchmark evidence')
    migration_text = '\n'.join(CLI_FRAMEWORK_MIGRATION_REQUIRES)
    issues.extend(
        f'.config/tooling/repo/cli_framework.toml: cyclopts migration gate missing {fragment!r}'
        for fragment in required_fragments
        if fragment not in migration_text
    )
    issues.extend(collect_cli_framework_migration_proof_gate_issues())


def _check_hosted_ci_required_tokens(
    issues: list[str],
    root: Path,
    *,
    surfaces: tuple[Path, ...] | None = None,
    required_tokens: tuple[str, ...] | None = None,
) -> None:
    selected_surfaces = surfaces if surfaces is not None else _HOSTED_CI_REQUIRED_TOKEN_SURFACES
    selected_tokens = required_tokens or _load_shared_hosted_ci_tokens(root)
    for rel_path in selected_surfaces:
        text = read_text(root / rel_path, encoding='utf-8')
        missing = tuple(token for token in selected_tokens if token not in text)
        if missing:
            issues.append(f'{rel_path}: missing shared hosted CI token(s): ' + '; '.join(missing))


def _load_shared_hosted_ci_tokens(root: Path) -> tuple[str, ...]:
    payload = load_toml_mapping(root / _CI_TEMPLATE_CONSISTENCY_POLICY_PATH, encoding='utf-8')
    rules = _mapping(payload.get('rules'))
    tokens = rules.get('shared_required_tokens')
    if not isinstance(tokens, list) or not all(isinstance(token, str) for token in tokens):
        raise TypeError(f'{_CI_TEMPLATE_CONSISTENCY_POLICY_PATH}: invalid shared CI tokens')
    return tuple(tokens)


def _check_hosted_gitlab_surfaces(
    issues: list[str],
    root: Path,
    default_python: str,
    portability_lanes: tuple[str, ...],
) -> None:
    expected_image = f'python:{default_python}'
    for rel_path in _HOSTED_GITLAB_SURFACES:
        payload = _read_yaml_mapping(root / rel_path)
        if payload.get('image') != expected_image:
            issues.append(f'{rel_path}: top-level image must be {expected_image}')
        before_script = _joined_lines(payload.get('before_script'))
        if 'export DI_EFFECT_PYTHON="${DI_EFFECT_PYTHON:-python}"' not in before_script:
            issues.append(f'{rel_path}: before_script must bind DI_EFFECT_PYTHON to python')
        if _PYTHON_RUNTIME_CHECK not in before_script:
            issues.append(f'{rel_path}: before_script must run check_python_runtime.sh')
        _check_gitlab_python_images(issues, rel_path, payload, expected_image)
        _check_gitlab_matrix_job(
            issues,
            rel_path,
            payload,
            job_name='python-portability',
            portability_lanes=portability_lanes,
            inherited_commands=_joined_lines(payload.get('before_script')),
        )


def _check_hosted_github_surfaces(
    issues: list[str],
    root: Path,
    default_python: str,
    portability_lanes: tuple[str, ...],
) -> None:
    for rel_path in _HOSTED_GITHUB_SURFACES:
        payload = _read_yaml_mapping(root / rel_path)
        env = _mapping(payload.get('env'))
        if env.get('DI_EFFECT_PYTHON') != 'python':
            issues.append(f'{rel_path}: env.DI_EFFECT_PYTHON must be python')
        content = read_text(root / rel_path, encoding='utf-8')
        if _PYTHON_RUNTIME_CHECK not in content:
            issues.append(f'{rel_path}: jobs must run check_python_runtime.sh')
        jobs = _mapping(payload.get('jobs'))
        matrix_job = _mapping(jobs.get('python-portability-matrix'))
        if not matrix_job:
            issues.append(f'{rel_path}: missing python-portability-matrix matrix job')
        else:
            _check_github_matrix_job(
                issues,
                rel_path,
                matrix_job,
                job_label='python-portability-matrix',
                portability_lanes=portability_lanes,
            )
        for job_name, job_payload in jobs.items():
            if job_name == 'python-portability-matrix':
                continue
            job = _mapping(job_payload)
            issues.extend(
                f'{rel_path}: job {job_name} setup-python must use {default_python}'
                for version in _github_setup_python_versions(job)
                if version != default_python
            )


def _check_local_emulator_surfaces(
    issues: list[str],
    root: Path,
    default_python: str,
    portability_lanes: tuple[str, ...],
) -> None:
    _check_local_act_fast(issues, root, default_python)
    _check_local_act_matrix(issues, root, portability_lanes)
    _check_local_gitlab_fast(issues, root, default_python)
    _check_local_gitlab_matrix(issues, root, portability_lanes)


def _check_active_runtime_guidance_surfaces(issues: list[str], root: Path) -> None:
    for rel_path in _iter_active_runtime_guidance_paths(root):
        text = read_text(root / rel_path, encoding='utf-8')
        if _check_obsolete_runtime_guidance_markers(issues, rel_path, text):
            continue
        _check_accepted_adr_runtime_authority(issues, rel_path, text)


def _iter_active_runtime_guidance_paths(root: Path) -> tuple[Path, ...]:
    seen: set[Path] = set()
    paths: list[Path] = []
    for pattern in _ACTIVE_RUNTIME_GUIDANCE_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if rel_path in seen:
                continue
            seen.add(rel_path)
            paths.append(rel_path)
    return tuple(sorted(paths))


def _check_obsolete_runtime_guidance_markers(
    issues: list[str],
    rel_path: Path,
    text: str,
) -> bool:
    found = False
    for marker in _OBSOLETE_RUNTIME_GUIDANCE_MARKERS:
        if marker not in text:
            continue
        found = True
        issues.append(
            f'{rel_path}: active runtime guidance must use {_PYTHON_AUTHORITY_SURFACE} '
            f'as Python runtime/portability authority; remove obsolete marker {marker!r}'
        )
    return found


def _check_accepted_adr_runtime_authority(
    issues: list[str],
    rel_path: Path,
    text: str,
) -> None:
    legacy_adr_path = rel_path.parts[:3] == ('docs', 'adr', 'accepted')
    decision_adr_path = rel_path.parts[:4] == ('docs', 'decisions', 'adr', 'accepted')
    if not legacy_adr_path and not decision_adr_path:
        return
    if _ACCEPTED_ADR_COMPATIBILITY_MARKER not in text:
        return
    if _PYTHON_AUTHORITY_SURFACE.as_posix() in text:
        return
    issues.append(
        f'{rel_path}: accepted ADR Python compatibility guidance must reference '
        f'{_PYTHON_AUTHORITY_SURFACE}'
    )


def _check_local_act_fast(issues: list[str], root: Path, default_python: str) -> None:
    rel_path = _LOCAL_GITHUB_FAST_SURFACE
    payload = _read_yaml_mapping(root / rel_path)
    jobs = _mapping(payload.get('jobs'))
    job = _mapping(jobs.get('ci-fast'))
    versions = _github_setup_python_versions(job)
    if versions != [default_python]:
        issues.append(f'{rel_path}: ci-fast setup-python must use {default_python}')
    if _PYTHON_RUNTIME_CHECK not in _joined_github_runs(job):
        issues.append(f'{rel_path}: ci-fast must run check_python_runtime.sh')


def _check_local_act_matrix(
    issues: list[str],
    root: Path,
    portability_lanes: tuple[str, ...],
) -> None:
    rel_path = _LOCAL_GITHUB_MATRIX_SURFACE
    payload = _read_yaml_mapping(root / rel_path)
    jobs = _mapping(payload.get('jobs'))
    job = _mapping(jobs.get('python-portability-matrix'))
    _check_local_act_matrix_job(issues, rel_path, job, portability_lanes)


def _check_local_act_matrix_job(
    issues: list[str],
    rel_path: Path,
    job: Mapping[str, object],
    portability_lanes: tuple[str, ...],
) -> None:
    _check_github_matrix_job(
        issues,
        rel_path,
        job,
        job_label='matrix job',
        portability_lanes=portability_lanes,
    )


def _check_github_matrix_job(
    issues: list[str],
    rel_path: Path,
    job: Mapping[str, object],
    *,
    job_label: str,
    portability_lanes: tuple[str, ...],
) -> None:
    matrix_versions = _github_strategy_python_versions(job)
    if matrix_versions != list(portability_lanes):
        expected = ', '.join(portability_lanes)
        issues.append(f'{rel_path}: {job_label} matrix python-version must be {expected}')
    versions = _github_setup_python_versions(job)
    if versions != ['${{ matrix.python-version }}']:
        issues.append(f'{rel_path}: {job_label} setup-python must use matrix.python-version')
    if _MATRIX_RUNTIME_CHECK not in _joined_github_runs(job):
        issues.append(f'{rel_path}: {job_label} must run check_python_runtime.sh in matrix mode')


def _check_local_gitlab_fast(issues: list[str], root: Path, default_python: str) -> None:
    rel_path = _LOCAL_GITLAB_FAST_SURFACE
    payload = _read_yaml_mapping(root / rel_path)
    job = _mapping(payload.get('ci_fast'))
    expected_image = f'python:{default_python}'
    if job.get('image') != expected_image:
        issues.append(f'{rel_path}: ci_fast image must be {expected_image}')
    before_script = _joined_lines(job.get('before_script'))
    if 'export DI_EFFECT_PYTHON="${DI_EFFECT_PYTHON:-python}"' not in before_script:
        issues.append(f'{rel_path}: ci_fast before_script must bind DI_EFFECT_PYTHON to python')
    if _PYTHON_RUNTIME_CHECK not in before_script:
        issues.append(f'{rel_path}: ci_fast before_script must run check_python_runtime.sh')


def _check_local_gitlab_matrix(
    issues: list[str],
    root: Path,
    portability_lanes: tuple[str, ...],
) -> None:
    rel_path = _LOCAL_GITLAB_MATRIX_SURFACE
    payload = _read_yaml_mapping(root / rel_path)
    _check_gitlab_matrix_job(
        issues,
        rel_path,
        payload,
        job_name='python_portability_matrix',
        portability_lanes=portability_lanes,
    )


def _check_gitlab_python_images(
    issues: list[str],
    rel_path: Path,
    payload: YamlMap,
    expected_image: str,
) -> None:
    for name, raw_job in payload.items():
        if name == 'python-portability' or not isinstance(raw_job, dict):
            continue
        job = cast('YamlMap', raw_job)
        image = job.get('image')
        if isinstance(image, str) and image.startswith('python:') and image != expected_image:
            issues.append(f'{rel_path}: job {name} image must be {expected_image}')


def _check_gitlab_matrix_job(
    issues: list[str],
    rel_path: Path,
    payload: YamlMap,
    *,
    job_name: str,
    portability_lanes: tuple[str, ...],
    inherited_commands: str = '',
) -> None:
    job = _mapping(payload.get(job_name))
    if not job:
        issues.append(f'{rel_path}: missing {job_name} matrix job')
        return
    variables = _mapping(job.get('variables'))
    if variables.get('DI_EFFECT_CI_PYTHON_MATRIX') != '1':
        issues.append(f'{rel_path}: {job_name} must set DI_EFFECT_CI_PYTHON_MATRIX=1')
    matrix_versions = _gitlab_matrix_python_versions(job)
    if matrix_versions != list(portability_lanes):
        expected = ', '.join(portability_lanes)
        issues.append(f'{rel_path}: {job_name} matrix PYTHON_VERSION must be {expected}')
    commands = inherited_commands + '\n' + _joined_lines(job.get('script'))
    if _PYTHON_RUNTIME_CHECK not in commands:
        issues.append(f'{rel_path}: {job_name} must run check_python_runtime.sh')


def _gitlab_matrix_python_versions(job: Mapping[str, object]) -> list[str]:
    parallel = _mapping(job.get('parallel'))
    matrix = parallel.get('matrix')
    if not isinstance(matrix, list):
        return []
    versions: list[str] = []
    for raw_item in matrix:
        item = _mapping(raw_item)
        version = item.get('PYTHON_VERSION')
        if isinstance(version, str):
            versions.append(version)
    return versions


def _github_strategy_python_versions(job: Mapping[str, object]) -> list[str]:
    strategy = _mapping(job.get('strategy'))
    matrix = _mapping(strategy.get('matrix'))
    versions = matrix.get('python-version')
    if not isinstance(versions, list):
        return []
    return [version for version in versions if isinstance(version, str)]


def _github_setup_python_versions(job: Mapping[str, object]) -> list[str]:
    versions: list[str] = []
    steps = job.get('steps')
    if not isinstance(steps, list):
        return versions
    for raw_step in steps:
        step = _mapping(raw_step)
        if step.get('uses') != 'actions/setup-python@v5':
            continue
        with_payload = _mapping(step.get('with'))
        version = with_payload.get('python-version')
        if isinstance(version, str):
            versions.append(version)
    return versions


def _joined_github_runs(job: Mapping[str, object]) -> str:
    steps = job.get('steps')
    if not isinstance(steps, list):
        return ''
    return '\n'.join(str(_mapping(step).get('run') or '') for step in steps)


def _read_yaml_mapping(path: Path) -> YamlMap:
    payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    if not isinstance(payload, dict):
        raise TypeError(f'{path}: expected YAML mapping')
    return cast('YamlMap', payload)


def _mapping(value: object) -> YamlMap:
    if isinstance(value, dict):
        return cast('YamlMap', value)
    return {}


def _joined_lines(value: object) -> str:
    if isinstance(value, list):
        return '\n'.join(str(item) for item in value)
    return str(value or '')
