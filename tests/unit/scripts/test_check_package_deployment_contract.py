"""Tests for scripts.checks.check_package_deployment_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.checks import check_package_deployment_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _write_contract_root(tmp_path: Path, *, include_build: bool = True) -> None:
    """Materialize the minimum contract surfaces under one temporary repo root."""
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'base': [],
                        'markers': {
                            "python_version >= '3.9'": ['build>=1.2'] if include_build else [],
                        },
                    }
                }
            }
        },
    )

    docs = {
        'packages/di-effect-tooling/docs/runbook-registry.md': (
            'python -m scripts.run.run_package_build\n'
            'var/artifacts/packages/\n'
            'python -m pip install -e packages/di-effect-core\n'
        ),
        'docs/operations/release/README.md': (
            'scripts.run.run_package_build\nvar/artifacts/packages/\n'
        ),
        'docs/operations/release/gitlab-release-guide.md': (
            'python -m scripts.run.run_package_build\n'
            'var/artifacts/packages/\n'
            'build_manifest.json\n'
        ),
        'docs/operations/release/release-notes-v030.md': 'var/artifacts/packages/\n',
    }
    for rel_path, content in docs.items():
        path = tmp_path / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_canonical_contract_surfaces(tmp_path: Path) -> None:
    _write_contract_root(tmp_path)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_missing_build_frontend_and_forbidden_release_surfaces(
    tmp_path: Path,
) -> None:
    _write_contract_root(tmp_path, include_build=False)
    release_guide = tmp_path / 'docs' / 'operations' / 'release' / 'gitlab-release-guide.md'
    release_guide.write_text(
        release_guide.read_text(encoding='utf-8')
        + 'packages/di-effect-core/dist/di_effect_core-0.3.0-py3-none-any.whl\n'
        + 'pip install -e packages/di-effect-core\n'
        + 'pip install git+ssh://git@example/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'pyproject.toml: missing canonical dev requirement for package build front-end `build`',
        'docs/operations/release/gitlab-release-guide.md: forbidden deployment surface legacy package dist/ artifact path',
        'docs/operations/release/gitlab-release-guide.md: forbidden deployment surface git subdirectory package install',
        'docs/operations/release/gitlab-release-guide.md: forbidden deployment surface editable package install in release surface',
    ]
