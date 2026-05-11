"""Tests for example-specific convergence-shape rules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_convergence_shape_rejects_example_output_owner_bypass(tmp_path: Path) -> None:
    """Example modules must reuse the shared example output owner."""
    write_text_fixture(
        tmp_path / 'examples' / 'demo.py',
        'from di_effect_stdlib.logging.output import ConsoleOutput\n\n'
        'def run():\n'
        '    return ConsoleOutput("di-effect.examples.demo")\n',
    )
    write_text_fixture(
        tmp_path / 'examples' / '_runtime' / 'output.py',
        'from di_effect_stdlib.logging.output import ConsoleOutput\n\n'
        'def example_output(name):\n'
        '    return ConsoleOutput(name)\n',
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('examples',))
    issues = module.convergence_shape_issues(
        snapshot,
        budget=module.ConvergenceShapeBudget(strict=True),
    )

    assert snapshot.example_output_owner_bypasses == (
        'examples/demo.py: use examples._runtime.output for example ConsoleOutput construction',
    )
    assert 'example_output_owner_bypasses:1: exceeds max 0' in issues
