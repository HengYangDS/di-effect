"""Tests for scripts.checks.check_internal_imports layering guards."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_internal_imports as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_layering_violations_flags_layer4_internal_import(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_core.injector.plan_ops\n',
    )
    violations = module._collect_layering_violations(tmp_path)  # noqa: SLF001
    assert any('scripts/runner.py:1' in item for item in violations)
    assert any('di_effect_core.injector.plan_ops' in item for item in violations)


def test_collect_layering_violations_skips_exempt_core_paths(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'runtime.py',
        'import di_effect_core.injector.plan_ops\n',
    )
    violations = module._collect_layering_violations(tmp_path)  # noqa: SLF001
    assert violations == []


def test_collect_layering_violations_flags_shadow_function_and_assignment(tmp_path: Path):
    _write(
        tmp_path / 'tools' / 'shadow.py',
        '\n'.join(
            [
                'def Result():',
                '    return 1',
                '',
                'Injector = object()',
                '',
                'def outer():',
                '    Computation = 2',
            ]
        )
        + '\n',
    )
    violations = module._collect_layering_violations(tmp_path)  # noqa: SLF001
    assert any('function "Result" shadows core primitive' in item for item in violations)
    assert any('assignment "Injector" shadows core primitive' in item for item in violations)
    assert all('Computation' not in item for item in violations)


def test_collect_layer_matrix_violations_flags_disallowed_package_edge(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / 'bridge.py',
        'import di_effect_data\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', True)
    monkeypatch.setattr(
        module,
        '_PACKAGE_LAYERS',
        {
            'di-effect-core': 'foundation',
            'di-effect-data': 'tier2',
        },
    )
    monkeypatch.setattr(module, '_PATH_LAYERS', {})
    monkeypatch.setattr(module, '_ORDERED_PATH_LAYERS', [])
    monkeypatch.setattr(module, '_ALLOWED_LAYER_IMPORTS', {'foundation': {'foundation'}})
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('packages',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert any('layer import violation' in item for item in violations)
    assert any('"foundation" -> "di-effect-data" (layer "tier2")' in item for item in violations)


def test_collect_layer_matrix_violations_applies_path_layer_policy(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_tooling\nimport di_effect_governance\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', True)
    monkeypatch.setattr(
        module,
        '_PACKAGE_LAYERS',
        {
            'di-effect-tooling': 'tooling',
            'di-effect-governance': 'tier5',
        },
    )
    monkeypatch.setattr(module, '_PATH_LAYERS', {'scripts/': 'scripts'})
    monkeypatch.setattr(module, '_ORDERED_PATH_LAYERS', [('scripts/', 'scripts')])
    monkeypatch.setattr(module, '_PATH_ALLOWED_PACKAGES', {'scripts/': {'di-effect-tooling'}})
    monkeypatch.setattr(module, '_ALLOWED_LAYER_IMPORTS', {'scripts': {'tooling'}})
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('scripts',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert len(violations) == 1
    assert 'di-effect-governance' in violations[0]


def test_collect_layer_matrix_violations_flags_missing_path_package_allowlist(
    tmp_path: Path, monkeypatch
):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_tooling\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', True)
    monkeypatch.setattr(
        module,
        '_PACKAGE_LAYERS',
        {
            'di-effect-tooling': 'tooling',
        },
    )
    monkeypatch.setattr(module, '_PATH_LAYERS', {'scripts/': 'scripts'})
    monkeypatch.setattr(module, '_ORDERED_PATH_LAYERS', [('scripts/', 'scripts')])
    monkeypatch.setattr(module, '_PATH_ALLOWED_PACKAGES', {})
    monkeypatch.setattr(module, '_ALLOWED_LAYER_IMPORTS', {'scripts': {'tooling'}})
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('scripts',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert len(violations) == 1
    assert 'path package-allowlist is missing' in violations[0]
    assert 'scripts/' in violations[0]


def test_collect_layer_matrix_violations_applies_path_package_allowlist(
    tmp_path: Path, monkeypatch
):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_data\nimport di_effect_cli\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', True)
    monkeypatch.setattr(
        module,
        '_PACKAGE_LAYERS',
        {
            'di-effect-data': 'tier2',
            'di-effect-cli': 'tier2',
        },
    )
    monkeypatch.setattr(module, '_PATH_LAYERS', {'scripts/': 'scripts'})
    monkeypatch.setattr(module, '_ORDERED_PATH_LAYERS', [('scripts/', 'scripts')])
    monkeypatch.setattr(module, '_PATH_ALLOWED_PACKAGES', {'scripts/': {'di-effect-data'}})
    monkeypatch.setattr(module, '_ALLOWED_LAYER_IMPORTS', {'scripts': {'tier2'}})
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('scripts',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert len(violations) == 1
    assert 'path package-allowlist violation' in violations[0]
    assert 'di-effect-cli' in violations[0]


def test_collect_layer_matrix_violations_applies_tests_path_package_allowlist(
    tmp_path: Path, monkeypatch
):
    _write(
        tmp_path / 'tests' / 'unit' / 'sample_test.py',
        'import di_effect_data\nimport di_effect_cli\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', True)
    monkeypatch.setattr(
        module,
        '_PACKAGE_LAYERS',
        {
            'di-effect-data': 'tier2',
            'di-effect-cli': 'tier2',
        },
    )
    monkeypatch.setattr(module, '_PATH_LAYERS', {'tests/': 'tests'})
    monkeypatch.setattr(module, '_ORDERED_PATH_LAYERS', [('tests/', 'tests')])
    monkeypatch.setattr(module, '_PATH_ALLOWED_PACKAGES', {'tests/': {'di-effect-data'}})
    monkeypatch.setattr(module, '_ALLOWED_LAYER_IMPORTS', {'tests': {'tier2'}})
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('tests',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert len(violations) == 1
    assert 'path package-allowlist violation' in violations[0]
    assert 'di-effect-cli' in violations[0]


def test_collect_layer_matrix_violations_skips_when_disabled(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / 'bridge.py',
        'import di_effect_data\n',
    )
    monkeypatch.setattr(module, '_LAYER_MATRIX_ENABLED', False)
    monkeypatch.setattr(module, '_LAYERING_SCAN_ROOTS', ('packages',))

    violations = module._collect_layer_matrix_violations(tmp_path)  # noqa: SLF001
    assert violations == []
