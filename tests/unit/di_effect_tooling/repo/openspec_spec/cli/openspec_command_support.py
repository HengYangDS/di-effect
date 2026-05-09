"""Shared OpenSpec CLI test fixtures.

Responsibility: own repeated OpenSpec command test payload builders and monkeypatch setup.
Usage: import from focused OpenSpec CLI test modules.
Boundary: test support only; production OpenSpec runtime remains package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

import pytest

import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness as change_completeness_module
import di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas as spec_deltas_module
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityContract,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.sections import (
    empty_proposal_capability_sections,
)
from di_effect_tooling.repo.openspec_change.model.snapshot import OpenSpecChangeSnapshot
from di_effect_tooling.repo.openspec_change.model.tasks_status import OpenSpecTasksStatus
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface.aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_change.surface.changed import ChangedRepoSurface
from di_effect_tooling.repo.openspec_changed.surface.model.aggregate import (
    OpenSpecChangedSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.model.change import (
    OpenSpecChangedChangeAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.model.routing import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.model.spec import OpenSpecChangedSpecAggregate
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _disable_reexec(monkeypatch: pytest.MonkeyPatch, module: object) -> None:  # noqa: ANN001
    monkeypatch.setattr(
        module,
        'maybe_reexec_module_in_host_env',
        lambda module_name, argv, *, root, reexec_env, env=None: None,
    )


def _patch_change_completeness_common(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    captured: List[str],
    audits: object,
) -> None:
    def _capture(message: object, **kwargs: object) -> None:  # noqa: ANN001
        captured.append(message)

    monkeypatch.setattr(change_completeness_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, change_completeness_module)
    monkeypatch.setattr(change_completeness_module, 'emit_report', _capture)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(
        change_completeness_module,
        'read_active_change_surface_aggregates',
        lambda *_a, **_kw: audits,
    )
    monkeypatch.setattr(
        change_completeness_module,
        'read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(),
    )
    monkeypatch.setattr(
        change_completeness_module,
        'routing_workspace_governance_findings_for_entries',
        lambda *_a, **_kw: (),
    )


def _audit(errors: object = (), warnings: object = (), routing_entries: object = ()) -> object:
    return TestNamespace(
        errors=tuple(errors),
        warnings=tuple(warnings),
        routing_entries=tuple(routing_entries),
    )


def _overlap(
    slug: object = 'demo',
    active_path: object = 'openspec/changes/demo/',
    archived_path: object = 'openspec/changes/archive/2026-03-30-demo/',
) -> object:
    return TestNamespace(
        slug=slug,
        active_path=active_path,
        archived_path=archived_path,
    )


def _consistency(
    *, duplicates: object = (), pending: object = (), active_dirs: object = ()
) -> object:
    duplicates = tuple(duplicates)
    pending = tuple(pending)
    active_dirs = tuple(active_dirs)
    return TestNamespace(
        duplicate_lifecycle_slugs=duplicates,
        pending_lifecycle_paths=pending,
        active_change_dirs=active_dirs,
        has_active_changes=bool(active_dirs),
        has_duplicate_lifecycle_slugs=bool(duplicates),
        has_pending_lifecycle_mutations=bool(pending),
        is_post_archive_closeout_pending=(not active_dirs and bool(pending)),
    )


def _aggregate(
    *,
    normalized_paths: Tuple[str, ...] = (),
    spec_touched: bool,
    code_touched: bool,
    issues: Tuple[str, ...] = (),
) -> OpenSpecChangedSurfaceAggregate:
    return _surface_aggregate(
        normalized_paths=normalized_paths,
        spec_touched=spec_touched,
        code_touched=code_touched,
        changed_spec_aggregate=OpenSpecChangedSpecAggregate(
            spec_path_audits=tuple(
                OpenSpecSpecPathAudit(
                    relative_path=issue.split(': ', 1)[0] if ': ' in issue else 'compat/path.md',
                    findings=(
                        OpenSpecSpecFinding(
                            relative_path=(
                                issue.split(': ', 1)[0] if ': ' in issue else 'compat/path.md'
                            ),
                            severity=OPENSPEC_SPEC_FINDING_ERROR,
                            category=OPENSPEC_SPEC_FINDING_LAYOUT,
                            code=f'compat_issue_{index}',
                            message=issue.split(': ', 1)[1] if ': ' in issue else issue,
                        ),
                    ),
                )
                for index, issue in enumerate(issues)
            )
        ),
    )


def _patch_spec_deltas_common(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    captured: List[str],
    changed_files: object,
) -> None:
    def _capture(message: object, **kwargs: object) -> None:  # noqa: ANN001
        captured.append(message)

    monkeypatch.setattr(spec_deltas_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, spec_deltas_module)
    monkeypatch.setattr(spec_deltas_module, 'git_changed_files', lambda *_a, **_kw: changed_files)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)


def _surface_aggregate(
    *,
    normalized_paths: Tuple[str, ...],
    spec_touched: bool,
    code_touched: bool,
    changed_change_aggregate: object = None,
    routing_surface_aggregate: object = None,
    changed_spec_aggregate: object = None,
) -> OpenSpecChangedSurfaceAggregate:
    if changed_change_aggregate is None:
        changed_change_aggregate = OpenSpecChangedChangeAggregate()
    if routing_surface_aggregate is None:
        routing_surface_aggregate = OpenSpecChangedRoutingSurfaceAggregate()
    if changed_spec_aggregate is None:
        changed_spec_aggregate = OpenSpecChangedSpecAggregate()
    return OpenSpecChangedSurfaceAggregate(
        surface=ChangedRepoSurface(
            normalized_paths=normalized_paths,
            spec_touched=spec_touched,
            code_touched=code_touched,
            active_change_dirs=(),
        ),
        changed_change_aggregate=changed_change_aggregate,
        routing_surface_aggregate=routing_surface_aggregate,
        changed_spec_aggregate=changed_spec_aggregate,
    )


def _routing_surface_aggregate(
    *,
    entries: Tuple[ChangeRoutingEntry, ...] = (),
    governance_findings: Tuple[OpenSpecRoutingFinding, ...] = (),
    findings: Tuple[OpenSpecRoutingFinding, ...] = (),
) -> OpenSpecChangedRoutingSurfaceAggregate:
    return OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=(
            OpenSpecChangeRoutingSurface(
                entries=entries,
                governance_findings=governance_findings,
                findings=findings,
            ),
        )
        if entries or governance_findings or findings
        else ()
    )


def _changed_change_aggregate(
    *,
    relative_folder: str,
    findings: Tuple[OpenSpecChangeFinding, ...],
) -> OpenSpecChangedChangeAggregate:
    folder = Path(*relative_folder.split('/'))
    snapshot = OpenSpecChangeSnapshot(
        folder=folder,
        proposal_contract=ProposalCapabilityContract(
            exists=True,
            sections=empty_proposal_capability_sections(),
            section_capabilities={
                NEW_CAPABILITIES_SECTION: (),
                MODIFIED_CAPABILITIES_SECTION: (),
            },
        ),
        tasks_status=OpenSpecTasksStatus(exists=True),
        existing_artifacts={
            '.openspec.yaml': True,
            'proposal.md': True,
            'tasks.md': True,
        },
    )
    return OpenSpecChangedChangeAggregate(
        change_aggregates=(
            OpenSpecChangeSurfaceAggregate(
                snapshot=snapshot,
                findings=findings,
            ),
        )
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, text, encoding='utf-8')


def _write_live_capability(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                '',
                '[families.spec-governance]',
                'description = "Capabilities that govern OpenSpec lifecycle authority, topology, and validation."',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'capability.toml',
        '\n'.join(
            [
                'family = "spec-governance"',
                'owner_object = "repo-openspec-validation-layer"',
                'primary_invariant = "repo-local validation"',
                'routing_question = "validation?"',
                'decision_axes = ["lifecycle", "surface", "consumer", "authority"]',
                '',
                '[recommended_facets]',
                'lifecycle = ["validation"]',
                'surface = ["schema"]',
                'consumer = ["human"]',
                'authority = ["repo-local"]',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'openspec' / 'specs' / 'openspec-validation' / 'spec.md',
        '# Spec\n\n## Purpose\n\nValidation capability.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_proposals(tmp_path: Path) -> None:
    _write(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md',
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Why',
                '',
                'Demo.',
                '',
                '## What Changes',
                '',
                'Demo.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: subject=proof-runtime; reuse=extend; change=retired validation',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )
    _write(
        tmp_path / 'openspec' / 'changes' / 'demo-metadata-gap' / 'proposal.md',
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Why',
                '',
                'Demo.',
                '',
                '## What Changes',
                '',
                'Demo.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                '- `openspec-validation`: facet:surface=schema',
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )
