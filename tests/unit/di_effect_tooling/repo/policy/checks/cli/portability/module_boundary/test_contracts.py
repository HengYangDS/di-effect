"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.module_boundary."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from attrs import evolve

import di_effect_tooling.repo.policy.checks.cli.portability.module_boundary as module
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_retired_module_dirs_detects_foundation_source_tree(tmp_path: Path) -> None:
    compat_src = tmp_path / 'packages' / 'di-effect-foundation' / 'src' / 'di_effect_foundation'
    (compat_src / 'runtime').mkdir(parents=True, exist_ok=True)
    (compat_src / 'packaging').mkdir(parents=True, exist_ok=True)
    (compat_src / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'runtime' / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'packaging' / '__init__.py').write_text('', encoding='utf-8')
    (compat_src / 'runtime' / 'alpha.py').write_text('value = 1\n', encoding='utf-8')
    (compat_src / 'packaging' / 'beta.py').write_text('value = 2\n', encoding='utf-8')

    dirs = module._retired_module_dirs(tmp_path)  # noqa: SLF001

    assert dirs == (compat_src,)


def test_main_emits_failure_report_for_boundary_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'main', evolve(module.main, resolve_root=lambda: tmp_path))
    compat_src = tmp_path / 'packages' / 'di-effect-foundation' / 'src' / 'di_effect_foundation'
    compat_src.mkdir(parents=True)

    exit_code = module.main()

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        ['retired_foundation_source:packages/di-effect-foundation/src/di_effect_foundation'],
        rows=[
            ('Retired source directories', 1),
        ],
        require_sections=True,
    )


def test_main_emits_success_when_boundary_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'main', evolve(module.main, resolve_root=lambda: tmp_path))

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Retired foundation module boundary passed.']
