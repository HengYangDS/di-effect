"""Tests for CI Python runtime policy routing."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

_HOSTED_GITLAB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/gitlab-ci.yml'),
    Path('.gitlab-ci.yml'),
)
_HOSTED_GITHUB_CI_SURFACES = (
    Path('.config/ci/templates/hosted/github-actions.yml'),
    Path('.github/workflows/ci.yml'),
)
_GITLAB_PYTHON_PORTABILITY_MATRIX_JOBS = [
    (Path('.config/ci/templates/hosted/gitlab-ci.yml'), 'python-portability'),
    (Path('.gitlab-ci.yml'), 'python-portability'),
    (Path('.config/ci/emulators/gitlab.matrix.yml'), 'python_portability_matrix'),
]
_GITHUB_PYTHON_PORTABILITY_MATRIX_JOBS = [
    (Path('.config/ci/templates/hosted/github-actions.yml'), 'python-portability-matrix'),
    (Path('.github/workflows/ci.yml'), 'python-portability-matrix'),
    (Path('.config/ci/emulators/act.matrix.yml'), 'python-portability-matrix'),
]
_CI_PYTHON_RUNTIME_CHECK = Path('.config/ci/scripts/check_python_runtime.sh')

# ============================================================================
# Private Helpers
# ============================================================================


def _read_surface(path: Path) -> str:
    return (repo_root() / path).read_text(encoding='utf-8')


def _read_yaml_surface(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(_read_surface(path))
    assert isinstance(payload, dict)
    return payload


def _python_policy_default() -> str:
    payload = tomllib.loads(_read_surface(Path('pyproject.toml')))
    policy = payload['tool']['di_effect']['python']
    return str(policy['default'])


def _runtime_authority() -> dict[str, Any]:
    payload = tomllib.loads(
        _read_surface(Path('.config/tooling/repo/python_portability_authority.toml'))
    )
    runtime = payload['runtime']
    assert isinstance(runtime, dict)
    return runtime


def _runtime_authority_lanes() -> list[str]:
    lanes = _runtime_authority()['portability_lanes']
    assert isinstance(lanes, list)
    return [str(item) for item in lanes]


def _joined_script_lines(value: object) -> str:
    if isinstance(value, list):
        return '\n'.join(str(item) for item in value)
    return str(value)


# ============================================================================
# Tests
# ============================================================================


def test_ci_python_runtime_check_uses_root_default_and_matrix_override() -> None:
    content = _read_surface(_CI_PYTHON_RUNTIME_CHECK)

    assert "payload['runtime']['default']" in content
    assert "payload['runtime']['portability_lanes']" in content
    assert 'DI_EFFECT_CI_PYTHON_MATRIX' in content
    assert 'PYTHON_VERSION is required when DI_EFFECT_CI_PYTHON_MATRIX=1.' in content
    assert 'is not declared in runtime portability lanes' in content
    assert 'DI_EFFECT_PYTHON' in content
    assert 'python resolves to ${actual}, expected ${expected}.' in content
    assert 'DI_EFFECT_PYTHON resolves to ${di_effect_actual}, expected ${expected}.' in content


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_non_matrix_jobs_inherit_default_python_image(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    default = _python_policy_default()

    assert payload['image'] == f'python:{default}'
    for job_name, job in payload.items():
        if job_name == 'python-portability' or not isinstance(job, dict):
            continue
        image = job.get('image')
        if isinstance(image, str) and image.startswith('python:'):
            assert image == f'python:{default}'


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_non_matrix_jobs_setup_default_python(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    default = _python_policy_default()
    jobs = payload['jobs']

    for job_name, job in jobs.items():
        if job_name == 'python-portability-matrix':
            continue
        steps = job.get('steps', [])
        versions = [
            step.get('with', {}).get('python-version')
            for step in steps
            if isinstance(step, dict) and step.get('uses') == 'actions/setup-python@v5'
        ]
        if not versions:
            step_runs = '\n'.join(
                str(step.get('run', '')) for step in steps if isinstance(step, dict)
            )
            assert 'di-effect ' not in step_runs
            continue
        assert set(versions) == {default}


@pytest.mark.parametrize('surface', _HOSTED_GITLAB_CI_SURFACES)
def test_hosted_gitlab_non_portability_jobs_assert_default_python(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    before_script = _joined_script_lines(payload['before_script'])
    docs_script = _joined_script_lines(payload['docs']['script'])

    assert 'export DI_EFFECT_PYTHON="${DI_EFFECT_PYTHON:-python}"' in before_script
    assert 'sh .config/ci/scripts/check_python_runtime.sh' in before_script
    assert before_script.index('export DI_EFFECT_PYTHON') < before_script.index(
        'sh .config/ci/scripts/check_python_runtime.sh'
    )
    assert docs_script.index(
        'sh .config/ci/scripts/install_node_from_nodesource.sh'
    ) < docs_script.index('sh .config/ci/scripts/check_python_runtime.sh')
    assert docs_script.index('sh .config/ci/scripts/check_python_runtime.sh') < docs_script.index(
        'sh .config/ci/scripts/install_mermaid_browser.sh'
    )


@pytest.mark.parametrize(
    ('surface', 'job_name'),
    _GITLAB_PYTHON_PORTABILITY_MATRIX_JOBS,
)
def test_gitlab_python_portability_matrix_asserts_matrix_python(
    surface: Path,
    job_name: str,
) -> None:
    payload = _read_yaml_surface(surface)
    job = payload[job_name]

    assert job['variables']['DI_EFFECT_CI_PYTHON_MATRIX'] == '1'
    matrix_versions = [item['PYTHON_VERSION'] for item in job['parallel']['matrix']]
    assert matrix_versions == _runtime_authority_lanes()
    if surface == Path('.config/ci/emulators/gitlab.matrix.yml'):
        script = _joined_script_lines(job['script'])
        assert 'sh .config/ci/scripts/check_python_runtime.sh' in script


@pytest.mark.parametrize(
    ('surface', 'job_name'),
    _GITHUB_PYTHON_PORTABILITY_MATRIX_JOBS,
)
def test_github_python_portability_matrix_versions_match_authority(
    surface: Path,
    job_name: str,
) -> None:
    payload = _read_yaml_surface(surface)
    job = payload['jobs'][job_name]

    assert job['strategy']['matrix']['python-version'] == _runtime_authority_lanes()


def test_local_gitlab_fast_asserts_default_python() -> None:
    payload = _read_yaml_surface(Path('.config/ci/emulators/gitlab.yml'))
    before_script = _joined_script_lines(payload['ci_fast']['before_script'])

    assert payload['ci_fast']['image'] == f'python:{_python_policy_default()}'
    assert 'export DI_EFFECT_PYTHON="${DI_EFFECT_PYTHON:-python}"' in before_script
    assert 'sh .config/ci/scripts/check_python_runtime.sh' in before_script


@pytest.mark.parametrize('surface', _HOSTED_GITHUB_CI_SURFACES)
def test_hosted_github_jobs_assert_python_runtime(surface: Path) -> None:
    payload = _read_yaml_surface(surface)
    content = _read_surface(surface)

    assert payload['env']['DI_EFFECT_PYTHON'] == 'python'
    assert 'sh .config/ci/scripts/check_python_runtime.sh' in content
    assert (
        'DI_EFFECT_CI_PYTHON_MATRIX=1 PYTHON_VERSION="${{ matrix.python-version }}" '
        'sh .config/ci/scripts/check_python_runtime.sh'
    ) in content


def test_local_act_fast_asserts_default_python_runtime() -> None:
    payload = _read_yaml_surface(Path('.config/ci/emulators/act.yml'))
    default = _python_policy_default()
    steps = payload['jobs']['ci-fast']['steps']
    versions = [
        step.get('with', {}).get('python-version')
        for step in steps
        if isinstance(step, dict) and step.get('uses') == 'actions/setup-python@v5'
    ]

    assert versions == [default]
    assert 'sh .config/ci/scripts/check_python_runtime.sh' in _read_surface(
        Path('.config/ci/emulators/act.yml')
    )


def test_local_act_matrix_asserts_matrix_python_runtime() -> None:
    payload = _read_yaml_surface(Path('.config/ci/emulators/act.matrix.yml'))
    steps = payload['jobs']['python-portability-matrix']['steps']
    versions = [
        step.get('with', {}).get('python-version')
        for step in steps
        if isinstance(step, dict) and step.get('uses') == 'actions/setup-python@v5'
    ]

    assert versions == ['${{ matrix.python-version }}']
    assert (
        'DI_EFFECT_CI_PYTHON_MATRIX=1 PYTHON_VERSION="${{ matrix.python-version }}" '
        'sh .config/ci/scripts/check_python_runtime.sh'
    ) in _read_surface(Path('.config/ci/emulators/act.matrix.yml'))
