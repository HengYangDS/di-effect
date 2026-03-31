"""Tests for scripts.checks.check_compat_public_api."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_compat_public_api as module

# ============================================================================
# Tests
# ============================================================================


def test_alias_violations_detect_private_alias():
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


def test_forwarding_violations_detect_private_name_forwarding():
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


def test_iter_targets_uses_policy_module_names(tmp_path: Path, monkeypatch):
    compat_src = tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat'
    compat_src.mkdir(parents=True, exist_ok=True)
    (compat_src / 'alpha.py').write_text('value = 1\n', encoding='utf-8')
    (compat_src / 'beta.py').write_text('value = 2\n', encoding='utf-8')
    monkeypatch.setattr(module, 'TARGET_MODULES', {'alpha.py', 'beta.py', 'missing.py'})

    targets = list(module._iter_targets(tmp_path))  # noqa: SLF001

    assert targets == [compat_src / 'alpha.py', compat_src / 'beta.py']


def test_main_emits_failure_report_when_violations_detected(monkeypatch, tmp_path: Path):
    reports = []
    target = tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat' / 'alpha.py'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [target])  # noqa: ARG005
    monkeypatch.setattr(module, '_scan', lambda path: [(7, 'private import alias "_zone"')])
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Compat public exports',
                rows=[('Files', 1)],
                issues=[
                    'packages/di-effect-compat/src/di_effect_compat/alpha.py:7: private import alias "_zone"'
                ],
                hint='export public names directly; avoid private alias forwarding',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_targets', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Compat public exports passed.']
