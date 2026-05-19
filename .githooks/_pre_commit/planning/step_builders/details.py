"""Private pre-commit planning detail helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitSemanticDetails:
    """Normalized detail strings for one pre-commit semantic plan."""

    routing: str
    semantic: str
    mirror: str
    semantic_enabled: bool


def _disabled_semantic_details(
    *,
    routing: str,
    semantic: str,
    mirror: str,
) -> _PreCommitSemanticDetails:
    """Return one disabled semantic-detail payload."""
    return _PreCommitSemanticDetails(
        routing=routing,
        semantic=semantic,
        mirror=mirror,
        semantic_enabled=False,
    )


def _pre_commit_semantic_details(
    *,
    has_staged_paths: bool,
    config_exists: bool,
) -> _PreCommitSemanticDetails:
    """Return normalized detail strings and semantic enablement for pre-commit planning."""
    mirror_detail = 'blocking semantic routing'
    if not has_staged_paths:
        return _disabled_semantic_details(
            routing='no staged files',
            semantic='no staged files',
            mirror='no staged files',
        )
    if not config_exists:
        return _disabled_semantic_details(
            routing='staged scope present',
            semantic='missing .pre-commit-config.yaml',
            mirror=mirror_detail,
        )
    return _PreCommitSemanticDetails(
        routing='staged scope present',
        semantic='staged scope present',
        mirror=mirror_detail,
        semantic_enabled=True,
    )


def _root_artifact_detail(root_artifact_required: bool) -> str:
    """Return the root-artifact plan detail string."""
    return 'cache expired or forced' if root_artifact_required else 'fresh cache'
