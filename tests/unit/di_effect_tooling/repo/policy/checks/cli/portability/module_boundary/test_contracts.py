"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.module_boundary."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.portability.module_boundary as module
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_iter_actual_modules_skips_package_init(tmp_path: Path) -> None:
    compat_src = tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat'
    (compat_src / 'runtime').mkdir(parents=True, exist_ok=True)
    (compat_src / 'packaging').mkdir(parents=True, exist_ok=True)
    (compat_src / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'runtime' / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'packaging' / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'runtime' / 'alpha.py').write_text('value = 1\n', encoding='utf-8')
    (compat_src / 'packaging' / 'beta.py').write_text('value = 2\n', encoding='utf-8')

    modules = list(module._iter_actual_modules(tmp_path))  # noqa: SLF001

    assert modules == ['packaging.beta', 'runtime.alpha']


def test_main_emits_failure_report_for_boundary_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'CANONICAL_MODULES', {'runtime.attrs', 'runtime.cache'})
    monkeypatch.setattr(
        module,
        '_iter_actual_modules',
        lambda root: ['runtime.attrs', 'runtime.rogue_module'],  # noqa: ARG005
    )

    exit_code = module.main()

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        [
            'missing_canonical_python_portability_module:runtime/cache.py',
            'unregistered_python_portability_module:runtime/rogue_module.py',
        ],
        rows=[
            ('Canonical modules', 2),
            ('Actual modules', 2),
        ],
        require_sections=True,
    )


def test_main_emits_success_when_boundary_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'CANONICAL_MODULES', {'runtime.attrs'})
    monkeypatch.setattr(
        module,
        '_iter_actual_modules',
        lambda root: ['runtime.attrs'],  # noqa: ARG005
    )

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Python portability module boundary passed.']
