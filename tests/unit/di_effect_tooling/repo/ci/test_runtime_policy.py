"""Tests for CI runtime policy validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.config.ci_runtime_policy as cli_module
import di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy as runtime_policy
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_ci_runtime_policy_passes_for_repository_surfaces() -> None:
    assert runtime_policy.collect_ci_runtime_policy_issues(repository_root()) == []


def test_ci_runtime_policy_cli_passes_for_repository_surfaces() -> None:
    assert cli_module.main([]) == 0


def test_ci_runtime_policy_composes_cli_framework_proof_gate_issues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        runtime_policy,
        'collect_cli_framework_migration_proof_gate_issues',
        lambda: ['cli proof gate issue'],
    )
    issues: list[str] = []

    runtime_policy._check_cli_framework_policy(issues)  # noqa: SLF001

    assert 'cli proof gate issue' in issues


def test_local_act_matrix_requires_python_runtime_check() -> None:
    issues: list[str] = []
    job = {
        'strategy': {'matrix': {'python-version': ['3.12', '3.13', '3.14']}},
        'steps': [
            {
                'uses': 'actions/setup-python@v5',
                'with': {'python-version': '${{ matrix.python-version }}'},
            },
            {'name': 'Install dev requirements', 'run': 'di-effect test run'},
        ],
    }

    runtime_policy._check_local_act_matrix_job(
        issues, Path('.config/ci/emulators/act.matrix.yml'), job, ('3.12', '3.13', '3.14')
    )  # noqa: SLF001

    assert issues == [
        '.config/ci/emulators/act.matrix.yml: matrix job must run check_python_runtime.sh '
        'in matrix mode'
    ]


def test_local_act_matrix_requires_authority_python_lanes() -> None:
    issues: list[str] = []
    job = {
        'strategy': {'matrix': {'python-version': ['3.12', '3.14']}},
        'steps': [
            {
                'uses': 'actions/setup-python@v5',
                'with': {'python-version': '${{ matrix.python-version }}'},
            },
            {
                'name': 'Runtime check',
                'run': (
                    'DI_EFFECT_CI_PYTHON_MATRIX=1 '
                    'PYTHON_VERSION="${{ matrix.python-version }}" '
                    'sh .config/ci/scripts/check_python_runtime.sh'
                ),
            },
        ],
    }

    runtime_policy._check_local_act_matrix_job(
        issues, Path('.config/ci/emulators/act.matrix.yml'), job, ('3.12', '3.13', '3.14')
    )  # noqa: SLF001

    assert issues == [
        '.config/ci/emulators/act.matrix.yml: matrix job matrix python-version must be '
        '3.12, 3.13, 3.14'
    ]
