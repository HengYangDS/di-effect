"""Tests for scripts.checks.check_assembly_dependency_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_assembly_dependency_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write_pyproject(path: Path, *, name: str, dependencies) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    dependency_lines = ['dependencies = [']
    for dependency in dependencies:
        dependency_lines.append(f'  "{dependency}",')
    dependency_lines.append(']')
    path.write_text(
        '\n'.join(
            [
                '[project]',
                f'name = "{name}"',
                'version = "0.1.0"',
                *dependency_lines,
            ]
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_core_forbidden_dependencies_detects_attrs():
    project = {
        'dependencies': [
            'attrs>=22.0',
            'di-effect-compat>=0.3.0',
        ],
        'optional-dependencies': {},
    }

    assert module._core_forbidden_dependencies(project) == ['attrs']


def test_main_passes_for_matching_contracts(monkeypatch, tmp_path):
    pyproject = tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml'
    _write_pyproject(
        pyproject,
        name='di-effect-core',
        dependencies=['di-effect-compat>=0.3.0'],
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_pyproject_paths', lambda root: (pyproject,))
    monkeypatch.setattr(
        module,
        'ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES',
        {'di-effect-core': ('di-effect-compat',)},
    )
    monkeypatch.setattr(module, 'ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS', ())

    assert module.main() == 0


def test_main_reports_missing_contract_row(monkeypatch, tmp_path):
    pyproject = tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml'
    _write_pyproject(
        pyproject,
        name='di-effect-core',
        dependencies=['di-effect-compat>=0.3.0'],
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_pyproject_paths', lambda root: (pyproject,))
    monkeypatch.setattr(module, 'ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES', {})
    monkeypatch.setattr(module, 'ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS', ())

    assert module.main() == 1
