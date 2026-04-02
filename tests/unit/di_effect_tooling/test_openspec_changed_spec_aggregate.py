"""Tests for di_effect_tooling.repo.openspec_changed.spec_aggregate."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_changed.spec_aggregate as module
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_DELTA_SPEC
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.path_audit import OpenSpecSpecPathAudit

# ============================================================================
# Helpers
# ============================================================================


def _finding(*, relative_path: str, category: str, code: str) -> OpenSpecSpecFinding:
    return OpenSpecSpecFinding(
        relative_path=relative_path,
        severity=OPENSPEC_SPEC_FINDING_ERROR,
        category=category,
        code=code,
        message='demo message',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_changed_spec_aggregate_flattens_audits() -> None:
    aggregate = module.build_changed_spec_aggregate(
        (
            OpenSpecSpecPathAudit(
                relative_path='openspec/specs/openspec-validation/spec.md',
                findings=(
                    _finding(
                        relative_path='openspec/specs/openspec-validation/spec.md',
                        category=OPENSPEC_SPEC_FINDING_LAYOUT,
                        code='missing_purpose',
                    ),
                ),
            ),
            OpenSpecSpecPathAudit(
                relative_path='openspec/changes/add-feature/specs/openspec-validation/spec.md',
                findings=(
                    _finding(
                        relative_path='openspec/changes/add-feature/specs/openspec-validation/spec.md',
                        category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                        code='delta_missing_must',
                    ),
                ),
            ),
        )
    )

    assert [audit.relative_path for audit in aggregate.spec_path_audits] == [
        'openspec/specs/openspec-validation/spec.md',
        'openspec/changes/add-feature/specs/openspec-validation/spec.md',
    ]
    assert [finding.code for finding in aggregate.findings] == [
        'missing_purpose',
        'delta_missing_must',
    ]
    assert [finding.code for finding in aggregate.blocking_findings] == [
        'missing_purpose',
        'delta_missing_must',
    ]
