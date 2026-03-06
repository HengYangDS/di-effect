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
