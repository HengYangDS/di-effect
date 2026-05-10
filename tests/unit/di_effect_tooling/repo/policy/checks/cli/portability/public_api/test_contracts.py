"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.public_api."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.portability.public_api as module
from di_effect_compat.runtime.attrs import evolve
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_alias_violations_detect_private_alias() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'import zoneinfo as _zone',
                'from importlib import resources as _resources',
            ]
        )
    )

    issues = module._alias_violations(tree)  # noqa: SLF001

    assert issues == [
        (1, 'private import alias "_zone"'),
        (2, 'private import alias "_resources"'),
    ]


def test_forwarding_violations_detect_private_name_forwarding() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                '_resources = object()',
                'resources = _resources',
            ]
        )
    )

    issues = module._forwarding_violations(tree)  # noqa: SLF001

    assert issues == [(2, 'public forwarding import from private "_resources"')]


def test_iter_targets_uses_canonical_source_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    compat_src = tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat'
    (compat_src / 'runtime').mkdir(parents=True, exist_ok=True)
    (compat_src / 'packaging').mkdir(parents=True, exist_ok=True)
    (compat_src / 'runtime' / 'alpha.py').write_text('value = 1\n', encoding='utf-8')
    (compat_src / 'packaging' / 'beta.py').write_text('value = 2\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'TARGET_PATHS',
        {
            'packages/di-effect-compat/src/di_effect_compat/runtime/alpha.py',
            'packages/di-effect-compat/src/di_effect_compat/packaging/beta.py',
            'packages/di-effect-compat/src/di_effect_compat/runtime/missing.py',
        },
    )

    targets = list(module._iter_targets(tmp_path))  # noqa: SLF001

    assert targets == [
        compat_src / 'packaging' / 'beta.py',
        compat_src / 'runtime' / 'alpha.py',
    ]


def test_main_emits_failure_report_when_violations_detected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    target = tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat' / 'alpha.py'

    patched_check = evolve(module.CLI_CHECK, resolve_root=lambda: tmp_path)
    monkeypatch.setattr(module, 'CLI_CHECK', patched_check)
    monkeypatch.setattr(module, 'main', patched_check)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [target])  # noqa: ARG005
    monkeypatch.setattr(module, '_scan', lambda path: [(7, 'private import alias "_zone"')])

    exit_code = module.main()

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        ['packages/di-effect-compat/src/di_effect_compat/alpha.py:7: private import alias "_zone"'],
        rows=[('Files', 1)],
        require_sections=True,
    )


def test_main_emits_success_when_scan_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    patched_check = evolve(module.CLI_CHECK, resolve_root=lambda: tmp_path)
    monkeypatch.setattr(module, 'CLI_CHECK', patched_check)
    monkeypatch.setattr(module, 'main', patched_check)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [])

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Python portability public exports passed.']
