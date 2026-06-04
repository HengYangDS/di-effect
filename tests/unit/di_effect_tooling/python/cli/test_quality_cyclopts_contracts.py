"""Cyclopts contracts for package-owned Python quality wrappers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from types import ModuleType

import pytest

import di_effect_tooling.python.cli.docformatter as docformatter_module
import di_effect_tooling.python.cli.docstr_coverage as docstr_coverage_module
import di_effect_tooling.python.cli.mypy.control as mypy_module
import di_effect_tooling.python.cli.pydoclint as pydoclint_module
import di_effect_tooling.python.cli.ruff as ruff_module
import di_effect_tooling.python.cli.ty as ty_module
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CYCLOPTS_APP,
)

# ============================================================================
# Test Data
# ============================================================================

QUALITY_CYCLOPTS_CASES: tuple[tuple[str, ModuleType, tuple[str, ...]], ...] = (
    (
        'repo.check.quality.docformatter',
        docformatter_module,
        ('repo check quality docformatter', '--log-json'),
    ),
    (
        'repo.check.quality.docstr-coverage',
        docstr_coverage_module,
        ('repo check quality docstr-coverage', '--docstr-config', '--targets-file'),
    ),
    (
        'repo.check.quality.mypy',
        mypy_module,
        ('repo check quality mypy', '--daemon', '--no-daemon', '--targets-file'),
    ),
    (
        'repo.check.quality.pydoclint',
        pydoclint_module,
        ('repo check quality pydoclint', '--explain-policy', '--targets-file'),
    ),
    (
        'repo.check.quality.ruff',
        ruff_module,
        ('repo check quality ruff', 'MODE', '--check', '--targets-file'),
    ),
    (
        'repo.check.quality.ty',
        ty_module,
        ('repo check quality ty', '--warn-only', '--targets-file'),
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('surface_id', 'module', 'help_tokens'), QUALITY_CYCLOPTS_CASES)
def test_quality_cli_declares_cyclopts_app_contract(
    surface_id: str,
    module: ModuleType,
    help_tokens: Sequence[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Python quality wrappers are governed Cyclopts leaf commands."""
    assert build_command_plane_tool_text(surface_id) == module.PUBLIC_COMMAND
    assert module.app is not None
    assert callable(module.main)

    spec = _registry_spec(surface_id)
    assert spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP
    assert spec.module == module.__name__

    help_result = module.main(['--help'])
    assert help_result == 0
    help_text = capsys.readouterr().out
    for token in help_tokens:
        assert token in help_text


def _registry_spec(surface_id: str) -> CommandPlaneCommandSpec:
    for spec in iter_command_plane_command_specs():
        if spec.surface_id == surface_id:
            return spec
    raise AssertionError(f'missing command-plane spec: {surface_id}')
