"""Tests for CI runtime policy validation."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.config.ci_runtime_policy as cli_module
import di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_optional_pydantic as pydantic_smoke
import di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy as runtime_policy
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_ci_runtime_policy_passes_for_repository_surfaces() -> None:
    assert runtime_policy.collect_ci_runtime_policy_issues(repository_root()) == []


def test_ci_runtime_policy_cli_passes_for_repository_surfaces() -> None:
    assert cli_module.main([]) == 0


def test_node_runtime_contract_uses_explicit_node_26_without_root_selector() -> None:
    root = repository_root()
    package = json.loads((root / 'tools/likec4/package.json').read_text(encoding='utf-8'))
    lock = json.loads((root / 'tools/likec4/package-lock.json').read_text(encoding='utf-8'))

    assert not (root / '.node-version').exists()
    assert package['engines']['node'] == '>=26'
    assert lock['packages']['']['engines']['node'] == '>=26'
    installer = (root / '.config/ci/scripts/install_node_from_nodesource.sh').read_text(
        encoding='utf-8'
    )
    assert 'node_major="${NODE_MAJOR:-26}"' in installer
    assert '.node-version' not in installer
    root_layout = (root / '.config/tooling/repo/repo_root_layout.toml').read_text(encoding='utf-8')
    assert '.node-version' not in root_layout
    for surface in (
        Path('.config/ci/templates/hosted/github-actions.yml'),
        Path('.github/workflows/ci.yml'),
    ):
        content = (root / surface).read_text(encoding='utf-8')
        assert content.count('node-version: "26"') == 3
        assert '.node-version' not in content
    for surface in (
        Path('.config/ci/templates/hosted/gitlab-ci.yml'),
        Path('.gitlab-ci.yml'),
    ):
        content = (root / surface).read_text(encoding='utf-8')
        assert '.install_node: &install_node' in content
        assert '*install_node' in content
        assert 'install_node_24' not in content


def test_hosted_ci_required_tokens_report_missing_entrypoint(tmp_path: Path) -> None:
    workflow = tmp_path / '.github' / 'workflows' / 'ci.yml'
    workflow.parent.mkdir(parents=True)
    workflow.write_text('name: CI\n', encoding='utf-8')
    issues: list[str] = []

    runtime_policy._check_hosted_ci_required_tokens(  # noqa: SLF001
        issues,
        tmp_path,
        surfaces=(Path('.github/workflows/ci.yml'),),
        required_tokens=('di-effect policy run --mode', '.pre-commit-fast.yaml'),
    )

    assert issues == [
        '.github/workflows/ci.yml: missing shared hosted CI token(s): '
        'di-effect policy run --mode; .pre-commit-fast.yaml'
    ]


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


def test_ci_runtime_policy_composes_pydantic_optional_boundary_issues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        runtime_policy,
        'collect_pydantic_optional_boundary_issues',
        lambda _root: ['pydantic optional boundary issue'],
    )
    issues: list[str] = []

    runtime_policy._check_pydantic_policy(issues, Path.cwd())  # noqa: SLF001

    assert 'pydantic optional boundary issue' in issues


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


def test_gitlab_optional_pydantic_smoke_requires_pyproject_profiles() -> None:
    issues: list[str] = []
    payload = _gitlab_optional_pydantic_payload(('governance',))

    pydantic_smoke.check_gitlab_optional_pydantic_smoke_jobs(
        issues,
        Path('.config/ci/templates/hosted/gitlab-ci.yml'),
        payload,
        profiles=('orchestration', 'governance'),
    )  # noqa: SLF001

    assert issues == [
        '.config/ci/templates/hosted/gitlab-ci.yml: tests-pydantic-profiles matrix PROFILE '
        'must be orchestration, governance'
    ]


def test_github_optional_pydantic_smoke_requires_pyproject_profiles() -> None:
    issues: list[str] = []
    payload = _github_optional_pydantic_payload(('governance',))

    pydantic_smoke.check_github_optional_pydantic_smoke_jobs(
        issues,
        Path('.config/ci/templates/hosted/github-actions.yml'),
        payload,
        profiles=('orchestration', 'governance'),
    )  # noqa: SLF001

    assert issues == [
        '.config/ci/templates/hosted/github-actions.yml: tests-pydantic-profiles matrix profile '
        'must be orchestration, governance'
    ]


def test_active_runtime_guidance_rejects_tox_ini_ssot_claim(tmp_path: Path) -> None:
    adr = tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-example.md'
    adr.parent.mkdir(parents=True)
    adr.write_text(
        '- **Compatibility**: Python 3.12-3.14; CI matrix SSOT in '
        '[`tox.ini`](../../../tox.ini) `envlist`\n',
        encoding='utf-8',
    )
    issues: list[str] = []

    runtime_policy._check_active_runtime_guidance_surfaces(issues, tmp_path)  # noqa: SLF001

    assert issues == [
        'docs/decisions/adr/accepted/adr-001-example.md: active runtime guidance must use '
        '.config/tooling/repo/python_portability_authority.toml as Python '
        "runtime/portability authority; remove obsolete marker 'CI matrix SSOT'"
    ]


@pytest.mark.parametrize(
    'adr_path',
    [
        Path('docs/decisions/adr/accepted/adr-001-example.md'),
        Path('docs/adr/accepted/adr-001-example.md'),
    ],
)
def test_accepted_adr_python_compatibility_requires_authority_reference(
    tmp_path: Path,
    adr_path: Path,
) -> None:
    adr = tmp_path / adr_path
    adr.parent.mkdir(parents=True)
    adr.write_text('- **Compatibility**: Python 3.12 runtime floor.\n', encoding='utf-8')
    issues: list[str] = []

    runtime_policy._check_active_runtime_guidance_surfaces(issues, tmp_path)  # noqa: SLF001

    assert issues == [
        f'{adr_path.as_posix()}: accepted ADR Python compatibility guidance must reference '
        '.config/tooling/repo/python_portability_authority.toml'
    ]


def test_active_runtime_guidance_rejects_retired_ruff_runtime_floor(tmp_path: Path) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True)
    runbook.write_text(
        '| RUN-91 | ruff | lint | stdout | Requires Python 3.7+. |\n',
        encoding='utf-8',
    )
    issues: list[str] = []

    runtime_policy._check_active_runtime_guidance_surfaces(issues, tmp_path)  # noqa: SLF001

    assert issues == [
        'docs/guides/reference/runbook-registry.md: active runtime guidance must use '
        '.config/tooling/repo/python_portability_authority.toml as Python '
        "runtime/portability authority; remove obsolete marker 'Requires Python 3.7+'"
    ]


def _gitlab_optional_pydantic_payload(profiles: tuple[str, ...]) -> dict[str, object]:
    return {
        'variables': {'ENABLE_PYDANTIC_PROFILES': '0'},
        'tests-pydantic': {
            'script': [
                'sh .config/ci/scripts/run_optional_pydantic_smoke.sh optional-pydantic '
                '.config/requirements/requirements-optional-pydantic.lock'
            ]
        },
        'tests-pydantic-profiles': {
            'parallel': {'matrix': [{'PROFILE': profile} for profile in profiles]},
            'rules': [{'if': '$ENABLE_PYDANTIC_PROFILES == "1"'}],
            'script': [
                'sh .config/ci/scripts/run_optional_pydantic_smoke.sh '
                'optional-pydantic-${PROFILE} '
                '.config/requirements/requirements-optional-pydantic-${PROFILE}.lock'
            ],
        },
    }


def _github_optional_pydantic_payload(profiles: tuple[str, ...]) -> dict[str, object]:
    return {
        'jobs': {
            'tests-pydantic': {
                'steps': [
                    {
                        'run': (
                            'sh .config/ci/scripts/run_optional_pydantic_smoke.sh '
                            'optional-pydantic '
                            '.config/requirements/requirements-optional-pydantic.lock'
                        )
                    }
                ]
            },
            'tests-pydantic-profiles': {
                'if': "${{ vars.ENABLE_PYDANTIC_PROFILES == '1' }}",
                'strategy': {'matrix': {'profile': list(profiles)}},
                'steps': [
                    {
                        'run': (
                            'sh .config/ci/scripts/run_optional_pydantic_smoke.sh '
                            'optional-pydantic-${{ matrix.profile }} '
                            '.config/requirements/requirements-optional-pydantic-'
                            '${{ matrix.profile }}.lock'
                        )
                    }
                ],
            },
        }
    }
