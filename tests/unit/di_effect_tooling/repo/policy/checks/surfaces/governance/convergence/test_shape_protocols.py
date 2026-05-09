"""Tests for convergence-shape protocol-specific findings."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_specs(root: Path, specs: Sequence[Tuple[str, str]]) -> None:
    """Write repository-relative fixture files."""
    for rel, text in specs:
        write_text_fixture(root / rel, text)


# ============================================================================
# Tests
# ============================================================================


def test_single_projection_artifact_sync_protocol_is_rejected(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'pkg' / 'single_projection_sync.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.runtime.artifacts.sync import write_artifact_projections',
                '',
                'def sync(projection):',
                '    write_artifact_projections([projection])',
            ]
        )
        + '\n',
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('pkg',))

    assert snapshot.artifact_sync_lifecycle_copies == ('pkg/single_projection_sync.py',)


def test_direct_issue_outcome_owner_bypass_protocol_is_rejected(tmp_path: Path) -> None:
    """Docs-quality and config checks must route through their semantic issue-check owners."""
    _write_specs(
        tmp_path,
        (
            (
                'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/corpus/copy.py',
                'from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/copy.py',
                'from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome\n',
            ),
        ),
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('packages',))
    issues = module.convergence_shape_issues(
        snapshot,
        budget=module.ConvergenceShapeBudget(strict=True),
    )

    assert snapshot.direct_issue_outcome_owner_bypass_copies == (
        'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/corpus/copy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/copy.py',
    )
    assert 'direct_issue_outcome_owner_bypass_copies:2: exceeds max 0' in issues
