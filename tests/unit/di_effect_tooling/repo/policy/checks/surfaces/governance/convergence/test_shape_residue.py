"""Tests for convergence-shape residue categories."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_convergence_shape_rejects_inactive_refactor_opportunity_commands(tmp_path: Path) -> None:
    """Refactor opportunity commands must stay backed by the active scanner."""
    write_text_fixture(
        tmp_path / 'pkg' / 'opportunity.py',
        'def command():\n'
        "    return run_local_prepared_command(locals(), overrides={'name': 'refactor-scan'}, runner=_run_inactive_opportunity_command)\n",
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('pkg',))
    issues = module.convergence_shape_issues(
        snapshot, budget=module.ConvergenceShapeBudget(strict=True)
    )

    assert snapshot.inactive_refactor_opportunity_commands == (
        'pkg/opportunity.py: refactor opportunity command is still bound to inactive placeholder',
    )
    assert 'inactive_refactor_opportunity_commands:1: exceeds max 0' in issues


def test_convergence_shape_rejects_dead_code_residue(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'pkg' / 'dead_code.py',
        'def missing():\n    pass\n\ndef unsupported():\n    raise NotImplementedError("later")\n',
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('pkg',))
    issues = module.convergence_shape_issues(
        snapshot, budget=module.ConvergenceShapeBudget(strict=True)
    )

    assert snapshot.dead_code_residue_copies == (
        'pkg/dead_code.py:2: bare pass hides missing semantics',
        'pkg/dead_code.py:5: NotImplementedError residue; use abstractmethod or a precise runtime exception',
    )
    assert 'dead_code_residue_copies:2: exceeds max 0' in issues
