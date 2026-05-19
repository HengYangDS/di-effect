"""Changed-surface OpenSpec aggregate readers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.openspec_change.surface.aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_change.surface.aggregate import read_change_surface_aggregate
from di_effect_tooling.repo.openspec_change.surface.changed import classify_changed_surface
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
from di_effect_tooling.repo.openspec_spec.delta.path_audit import audit_openspec_markdown_paths
from di_effect_tooling.repo.openspec_spec.delta.policy import CODE_PREFIXES
from di_effect_tooling.repo.openspec_spec.delta.policy import IGNORED_PREFIXES
from di_effect_tooling.repo.openspec_spec.delta.policy import SPEC_PREFIXES

# ============================================================================
# Public API
# ============================================================================


def read_openspec_changed_surface_aggregate(
    root: Path,
    changed_paths: Iterable[str],
    *,
    spec_prefixes: Iterable[str] = SPEC_PREFIXES,
    code_prefixes: Iterable[str] = CODE_PREFIXES,
    ignored_prefixes: Iterable[str] = IGNORED_PREFIXES,
) -> OpenSpecChangedSurfaceAggregate:
    """Return one aggregate for a changed path set under OpenSpec governance."""
    surface = classify_changed_surface(
        root,
        changed_paths,
        spec_prefixes=spec_prefixes,
        code_prefixes=code_prefixes,
        ignored_prefixes=ignored_prefixes,
    )
    if not surface.spec_touched:
        return OpenSpecChangedSurfaceAggregate(surface=surface)

    change_aggregates = tuple(
        read_change_surface_aggregate(folder) for folder in surface.active_change_dirs
    )
    return OpenSpecChangedSurfaceAggregate(
        surface=surface,
        changed_change_aggregate=build_changed_change_aggregate(change_aggregates),
        routing_surface_aggregate=build_changed_routing_surface_aggregate(change_aggregates),
        changed_spec_aggregate=build_changed_spec_aggregate(
            audit_openspec_markdown_paths(root, surface.normalized_paths)
        ),
    )


def build_changed_change_aggregate(
    change_aggregates: Sequence[OpenSpecChangeSurfaceAggregate],
) -> OpenSpecChangedChangeAggregate:
    """Return one changed-scope change aggregate from change aggregates."""
    return OpenSpecChangedChangeAggregate(change_aggregates=tuple(change_aggregates))


def build_changed_routing_surface_aggregate(
    change_aggregates: Sequence[OpenSpecChangeSurfaceAggregate],
) -> OpenSpecChangedRoutingSurfaceAggregate:
    """Return one changed-scope routing aggregate from change aggregates."""
    return OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=tuple(aggregate.routing_surface for aggregate in change_aggregates),
    )


def build_changed_spec_aggregate(
    spec_path_audits: Sequence[OpenSpecSpecPathAudit],
) -> OpenSpecChangedSpecAggregate:
    """Return one changed-scope spec aggregate from spec-path audits."""
    return OpenSpecChangedSpecAggregate(spec_path_audits=tuple(spec_path_audits))
