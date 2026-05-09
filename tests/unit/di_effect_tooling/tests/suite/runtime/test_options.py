"""Tests for default test-suite runtime options."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.tests.suite.runtime.options import apply_selection_presets
from di_effect_tooling.tests.suite.runtime.options import kernel_convergence_close_first_pytest_args
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_kernel_convergence_close_first_selectors_exist() -> None:
    selectors = kernel_convergence_close_first_pytest_args(Path.cwd())

    assert selectors
    for selector in selectors:
        assert (Path.cwd() / selector.split('::', 1)[0]).exists()


def test_apply_selection_presets_keeps_user_pytest_args() -> None:
    args = TestNamespace(
        fast=False,
        kernel_convergence_close_first=True,
        pytest_args=['-k', 'governance'],
    )

    apply_selection_presets(args)

    assert args.fast is True
    assert args.pytest_args[-2:] == ['-k', 'governance']
    assert 'tests/unit/di_effect_cli/test_command_plane_governance.py' in args.pytest_args
