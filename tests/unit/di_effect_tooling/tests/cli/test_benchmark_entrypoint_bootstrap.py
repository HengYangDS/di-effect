"""Regression coverage for benchmark command-plane ownership."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from tests.unit.di_effect_tooling.support.repo_path_bootstrap import (
    collect_repo_path_bootstrap_offenders,
)

# ============================================================================
# Test Data
# ============================================================================

BENCHMARK_ENTRYPOINTS = (
    (
        'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py',
        'di_effect_tooling.tests.cli.benchmark_baseline',
    ),
    (
        'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py',
        'di_effect_tooling.tests.cli.benchmark_compare',
    ),
)

# ============================================================================
# Tests
# ============================================================================


def test_benchmark_entrypoints_bootstrap_before_repo_imports() -> None:
    assert (
        collect_repo_path_bootstrap_offenders(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/benchmarks'
        )
        == ()
    )


@pytest.mark.parametrize(('rel_path', 'module_name'), BENCHMARK_ENTRYPOINTS)
def test_benchmark_modules_do_not_carry_direct_path_bootstrap(
    rel_path: str, module_name: str
) -> None:
    del module_name
    text = Path(rel_path).read_text(encoding='utf-8')
    assert 'repo_path_bootstrap' not in text
    assert "if __name__ == '__main__':" not in text


@pytest.mark.parametrize(('rel_path', 'module_name'), BENCHMARK_ENTRYPOINTS)
def test_benchmark_modules_are_command_plane_bound(rel_path: str, module_name: str) -> None:
    del rel_path
    bound_modules = {
        bound_module
        for spec in iter_command_plane_command_specs()
        for bound_module in spec.bound_modules
    }

    assert module_name in bound_modules
