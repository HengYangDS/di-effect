"""Tests for scripts.checks.check_import_boundary_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.checks import check_import_boundary_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_internal_module_boundary_violations_flags_forbidden_import(tmp_path: Path):
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_core.injector.plan_ops\n')

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('scripts/runner.py:1' in item for item in violations)
    assert any('di_effect_core.injector.plan_ops' in item for item in violations)


def test_collect_internal_module_boundary_violations_skips_exempt_paths(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'runtime.py',
        'import di_effect_core.injector.plan_ops\n',
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_internal_module_boundary_violations_flags_shadowing(tmp_path: Path):
    _write(
        tmp_path / 'tools' / 'shadow.py',
        'def Result():\n    return 1\n\nInjector = object()\n',
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('function "Result" shadows core primitive' in item for item in violations)
    assert any('assignment "Injector" shadows core primitive' in item for item in violations)


def test_collect_source_scope_violations_flags_disallowed_package(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_tooling\nimport di_effect_governance\n',
    )
    monkeypatch.setattr(
        module,
        '_ORDERED_SOURCE_SCOPE_ROWS',
        [SimpleNamespace(path_prefix='scripts/', source_scope_id='act:repo-scripts')],
    )
    monkeypatch.setattr(
        module, '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX', {'scripts/': {'di-effect-tooling'}}
    )
    monkeypatch.setattr(module, '_SCAN_ROOTS', ('scripts',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert len(violations) == 1
    assert 'di-effect-governance' in violations[0]
    assert 'act:repo-scripts' in violations[0]


def test_collect_source_scope_violations_flags_missing_scope(tmp_path: Path, monkeypatch):
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_tooling\n')
    monkeypatch.setattr(module, '_ORDERED_SOURCE_SCOPE_ROWS', [])
    monkeypatch.setattr(module, '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX', {})
    monkeypatch.setattr(module, '_SCAN_ROOTS', ('scripts',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'scripts/runner.py:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'
    ]
