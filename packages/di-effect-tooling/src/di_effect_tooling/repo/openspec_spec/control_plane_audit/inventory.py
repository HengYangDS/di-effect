"""OpenSpec SDD control-plane audit row inventory.

Responsibility: own the canonical read-only audit rows for OpenSpec SDD control-plane review.
Usage: import from the control-plane audit report builder and focused inventory tests.
Boundary: row inventory only; payload assembly, integrity checks, and Markdown rendering stay
separate.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import command_audit_row
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import path_audit_row
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import (
    projection_audit_row,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.row_contract import residual_audit_row
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    FACET_DIMENSION_AUTHORITY,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    FACET_DIMENSION_CONSUMER,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    FACET_DIMENSION_EXECUTION,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    FACET_DIMENSION_LIFECYCLE,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import FACET_DIMENSION_SURFACE
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    LIFECYCLE_STAGE_PROJECTION_GENERATION,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    LIFECYCLE_STAGE_REVIEW_CLOSEOUT,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    LIFECYCLE_STAGE_TRUTH_AUTHORING,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    LIFECYCLE_STAGE_VALIDATION_GATE,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

MUTABLE_TRUTH = 'mutable_truth'
DERIVED_PROJECTION = 'derived_projection'
VALIDATION_GATE = 'validation_gate'
RESIDUAL_REVIEW_SIGNAL = 'residual_review_signal'

BOUNDARY_CLASSES: tuple[Mapping[str, str], ...] = (
    {
        'id': MUTABLE_TRUTH,
        'title': 'Mutable Truth',
        'description': 'Surfaces that own OpenSpec requirements, topology metadata, policy, or lifecycle history.',
    },
    {
        'id': DERIVED_PROJECTION,
        'title': 'Derived Projection',
        'description': 'Generated or report-only surfaces derived from mutable OpenSpec truth.',
    },
    {
        'id': VALIDATION_GATE,
        'title': 'Validation Gate',
        'description': 'Read-only commands that enforce OpenSpec contracts without owning truth.',
    },
    {
        'id': RESIDUAL_REVIEW_SIGNAL,
        'title': 'Residual Review Signal',
        'description': 'Evidence classes that require human acceptance before any mutation occurs.',
    },
)
BOUNDARY_RATIONALES = {
    boundary_class['id']: boundary_class['description'] for boundary_class in BOUNDARY_CLASSES
}
BOUNDARY_BRIDGES = {
    MUTABLE_TRUTH: {
        'lifecycle_stage': LIFECYCLE_STAGE_TRUTH_AUTHORING,
        'facet_dimensions': (FACET_DIMENSION_AUTHORITY, FACET_DIMENSION_LIFECYCLE),
    },
    DERIVED_PROJECTION: {
        'lifecycle_stage': LIFECYCLE_STAGE_PROJECTION_GENERATION,
        'facet_dimensions': (FACET_DIMENSION_CONSUMER, FACET_DIMENSION_SURFACE),
    },
    VALIDATION_GATE: {
        'lifecycle_stage': LIFECYCLE_STAGE_VALIDATION_GATE,
        'facet_dimensions': (FACET_DIMENSION_EXECUTION, FACET_DIMENSION_SURFACE),
    },
    RESIDUAL_REVIEW_SIGNAL: {
        'lifecycle_stage': LIFECYCLE_STAGE_REVIEW_CLOSEOUT,
        'facet_dimensions': (FACET_DIMENSION_CONSUMER, FACET_DIMENSION_LIFECYCLE),
    },
}

# ============================================================================
# Public API
# ============================================================================


def boundary_class_definitions() -> tuple[dict[str, str], ...]:
    """Return audit boundary-class definitions."""
    return tuple(dict(boundary_class) for boundary_class in BOUNDARY_CLASSES)


def boundary_class_ids() -> tuple[str, ...]:
    """Return canonical audit boundary-class ids."""
    return tuple(boundary_class['id'] for boundary_class in BOUNDARY_CLASSES)


def build_control_plane_audit_rows(root: Path) -> tuple[dict[str, object], ...]:
    """Build canonical read-only SDD control-plane audit rows."""
    specs_count = _glob_count(root, 'openspec/specs/*/spec.md')
    profile_count = _glob_count(root, 'openspec/specs/*/capability.toml')
    active_change_count = _active_change_count(root)
    archive_count = _archive_change_count(root)
    return _with_boundary_contracts(
        (
            path_audit_row(
                'live-capability-specs',
                MUTABLE_TRUTH,
                'Live capability specs',
                'Normative capability requirements and scenarios.',
                'openspec/specs/*/spec.md',
                owner_capability='taxonomy-governance',
                observed_count=specs_count,
            ),
            path_audit_row(
                'capability-local-profiles',
                MUTABLE_TRUTH,
                'Capability-local profiles',
                'Support metadata for owner tuples, routing questions, and facet hints.',
                'openspec/specs/*/capability.toml',
                owner_capability='taxonomy-governance',
                observed_count=profile_count,
            ),
            path_audit_row(
                'dynamic-facet-policy',
                MUTABLE_TRUTH,
                'Dynamic facet policy',
                'Tracked vocabulary and coverage policy for proposal and profile facet metadata.',
                '.config/tooling/repo/openspec_dynamic_facets.toml',
                owner_capability='taxonomy-governance',
                observed_count=_path_exists_count(
                    root, '.config/tooling/repo/openspec_dynamic_facets.toml'
                ),
            ),
            path_audit_row(
                'active-changes',
                MUTABLE_TRUTH,
                'Active OpenSpec changes',
                'In-flight proposal, task, design, and delta lifecycle surfaces.',
                'openspec/changes/*/',
                owner_capability='openspec-validation',
                observed_count=active_change_count,
                required_count=0,
                covered_reason='active change surface is present; zero active changes is an idle lifecycle state',
            ),
            path_audit_row(
                'archive-history',
                MUTABLE_TRUTH,
                'Archived OpenSpec history',
                'Closed proposal history retained as immutable lifecycle record.',
                'openspec/changes/archive/',
                owner_capability='openspec-validation',
                observed_count=archive_count,
                required_count=0,
                covered_reason='archive surface is present; archive inventory count is review context',
            ),
            path_audit_row(
                'taxonomy-overview',
                DERIVED_PROJECTION,
                'Taxonomy overview',
                'Generated navigation and routing projection over live capability profiles.',
                'openspec/specs/README.md',
                owner_capability='openspec-validation',
                observed_count=_path_exists_count(root, 'openspec/specs/README.md'),
                generator_command=build_command_plane_tool_text('repo.openspec.taxonomy.check'),
            ),
            projection_audit_row(
                'routing-signals-report',
                DERIVED_PROJECTION,
                'Routing signals',
                'Advisory route coverage, facet pressure, and residual governance report.',
                command=build_command_plane_tool_text('repo.openspec.routing-signals'),
                report_json=OPENSPEC_ARTIFACTS.routing_signals.report_json,
                report_markdown=OPENSPEC_ARTIFACTS.routing_signals.report_markdown,
                owner_capability='openspec-validation',
            ),
            projection_audit_row(
                'profile-repair-plan',
                DERIVED_PROJECTION,
                'Profile repair plan',
                'Bounded review queue derived from routing-signal profile pressure.',
                command=build_command_plane_tool_text('repo.openspec.profile-repair.plan'),
                report_json=OPENSPEC_ARTIFACTS.profile_repair_plan.report_json,
                report_markdown=OPENSPEC_ARTIFACTS.profile_repair_plan.report_markdown,
                owner_capability='openspec-validation',
            ),
            projection_audit_row(
                'sdd-control-plane-audit-report',
                DERIVED_PROJECTION,
                'SDD control-plane audit report',
                'This read-only boundary-class evidence projection.',
                command=build_command_plane_tool_text('repo.openspec.control-plane-audit'),
                report_json=OPENSPEC_ARTIFACTS.control_plane_audit.report_json,
                report_markdown=OPENSPEC_ARTIFACTS.control_plane_audit.report_markdown,
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'change-completeness-gate',
                VALIDATION_GATE,
                'Change completeness gate',
                'Enforces active proposal completeness and proposal-capability consistency.',
                build_command_plane_tool_text('repo.openspec.check.change-completeness'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'spec-deltas-gate',
                VALIDATION_GATE,
                'Spec deltas gate',
                'Requires OpenSpec deltas for changed implementation surfaces.',
                build_command_plane_tool_text('repo.openspec.check.spec-deltas'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'live-spec-diff-gate',
                VALIDATION_GATE,
                'Live spec diff gate',
                'Protects live scenario retention and requires removal or rename authorization.',
                build_command_plane_tool_text('repo.openspec.check.live-spec-diff'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'spec-topology-gate',
                VALIDATION_GATE,
                'Spec topology gate',
                'Detects ambiguous live requirement and scenario topology anchors.',
                build_command_plane_tool_text('repo.openspec.check.spec-topology'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'capability-profiles-gate',
                VALIDATION_GATE,
                'Capability profiles gate',
                'Checks profile presence, owner tuple uniqueness, and facet vocabulary references.',
                build_command_plane_tool_text('repo.openspec.check.capability-profiles'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'taxonomy-check-gate',
                VALIDATION_GATE,
                'Taxonomy check gate',
                'Checks the generated taxonomy overview against live capability profiles.',
                build_command_plane_tool_text('repo.openspec.taxonomy.check'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'artifact-paths-gate',
                VALIDATION_GATE,
                'Artifact paths gate',
                'Rejects noncanonical OpenSpec artifact path mentions in governed text.',
                build_command_plane_tool_text('repo.openspec.check.artifact-paths'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'archive-layout-gate',
                VALIDATION_GATE,
                'Archive layout gate',
                'Checks canonical OpenSpec archive layout.',
                build_command_plane_tool_text('repo.openspec.archive-layout', '--check'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'official-change-validation',
                VALIDATION_GATE,
                'Official change validation',
                'Delegates active change validation to the official OpenSpec CLI.',
                build_command_plane_tool_text('repo.openspec.official', 'validate', '--changes'),
                owner_capability='openspec-validation',
            ),
            command_audit_row(
                'official-spec-validation',
                VALIDATION_GATE,
                'Official spec validation',
                'Delegates live spec validation to the official OpenSpec CLI.',
                build_command_plane_tool_text('repo.openspec.official', 'validate', '--specs'),
                owner_capability='openspec-validation',
            ),
            residual_audit_row(
                'archived-invalid-facet-diagnostics',
                RESIDUAL_REVIEW_SIGNAL,
                'Archived invalid facet diagnostics',
                'Archived facet metadata that no longer resolves through the tracked dynamic facet policy.',
                evidence_command=build_command_plane_tool_text('repo.openspec.routing-signals'),
                related_path='openspec/changes/archive/',
                residual_disposition=residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
                resolution_channel=residual.RESOLUTION_CHANNEL_ROUTING_REVIEW,
                closure_action='retain archive history unless an explicit OpenSpec change accepts repair',
            ),
            residual_audit_row(
                'no-history-live-capabilities',
                RESIDUAL_REVIEW_SIGNAL,
                'No-history live capability signals',
                'Live capabilities without scanned proposal history, treated as adoption evidence.',
                evidence_command=build_command_plane_tool_text('repo.openspec.routing-signals'),
                related_path='openspec/specs/',
                residual_disposition=residual.RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE,
                resolution_channel=residual.RESOLUTION_CHANNEL_ROUTING_REVIEW,
                closure_action='review routing evidence before declaring new capability history debt',
            ),
            residual_audit_row(
                'stale-generated-projections',
                RESIDUAL_REVIEW_SIGNAL,
                'Stale generated projection signals',
                'Generated taxonomy or artifact projections that must be regenerated by their owner commands.',
                evidence_command=build_command_plane_tool_text('repo.openspec.taxonomy.check'),
                related_path='openspec/specs/README.md',
                residual_disposition=residual.RESIDUAL_DISPOSITION_PROJECTION_REGENERATION,
                resolution_channel=residual.RESOLUTION_CHANNEL_PROJECTION_REGENERATION,
                closure_action='rerun the owning projection command through an explicit change',
            ),
            residual_audit_row(
                'workspace-lifecycle-residue',
                RESIDUAL_REVIEW_SIGNAL,
                'Workspace lifecycle residue',
                'Pending active or archived lifecycle mutations after OpenSpec archive operations.',
                evidence_command=build_command_plane_tool_text(
                    'repo.openspec.check.change-completeness'
                ),
                related_path='openspec/changes/',
                residual_disposition=residual.RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT,
                resolution_channel=residual.RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT,
                closure_action='complete commit or closeout lifecycle before treating residue as clear',
            ),
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _glob_count(root: Path, pattern: str) -> int:
    return len(tuple(root.glob(pattern)))


def _path_exists_count(root: Path, relative_path: str) -> int:
    return int((root / relative_path).exists())


def _active_change_count(root: Path) -> int:
    changes_root = root / 'openspec' / 'changes'
    if not changes_root.is_dir():
        return 0
    return sum(
        1
        for child in changes_root.iterdir()
        if child.is_dir() and child.name != 'archive' and not child.name.startswith('.')
    )


def _archive_change_count(root: Path) -> int:
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return 0
    return sum(1 for child in archive_root.iterdir() if child.is_dir())


def _with_boundary_contracts(rows: tuple[dict[str, object], ...]) -> tuple[dict[str, object], ...]:
    return tuple(_with_boundary_contract(row) for row in rows)


def _with_boundary_contract(row: dict[str, object]) -> dict[str, object]:
    boundary_class = str(row.get('boundary_class', '')).strip()
    bridge = BOUNDARY_BRIDGES.get(boundary_class, {})
    return {
        **row,
        'boundary_rationale': BOUNDARY_RATIONALES.get(boundary_class, ''),
        'lifecycle_stage': str(bridge.get('lifecycle_stage', '')),
        'facet_dimensions': list(bridge.get('facet_dimensions', ())),
    }
