"""Hook-safe governance bindings."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from functools import partial
from pathlib import Path

from _hook.repo.surfaces.runtime import load_repo_changed_scope_frontloading_module

# ============================================================================
# Types and Constants
# ============================================================================

_GovernanceFactsMaterializer = Callable[..., tuple[dict[str, object], str]]

# ============================================================================
# Private Helpers
# ============================================================================


def _bind_resolved_governance_facts_materializer(
    *,
    governance_manifest_output_path: Path,
) -> _GovernanceFactsMaterializer:
    """Bind one hook-local governance-facts materializer to its canonical output path."""
    frontloading_runtime = load_repo_changed_scope_frontloading_module()
    return partial(
        _materialize_resolved_governance_facts_with_bound_output,
        materialize=frontloading_runtime.materialize_resolved_governance_facts_and_bind_env,
        governance_manifest_output_path=governance_manifest_output_path,
    )


def _materialize_resolved_governance_facts_with_bound_output(
    root: Path,
    *,
    paths: Sequence[str],
    materialize: _GovernanceFactsMaterializer,
    governance_manifest_output_path: Path,
) -> tuple[dict[str, object], str]:
    """Materialize canonical governance facts for one hook scope."""
    return materialize(
        {},
        root=root,
        paths=paths,
        output_path=governance_manifest_output_path,
    )
