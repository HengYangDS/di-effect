"""Tests for scripts.checks.check_compat_public_api."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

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
