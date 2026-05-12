"""Shared changed-scope bootstrap for local hosted-CI emulators.

Responsibility: materialize host working-tree governance facts before emulator container
execution and project them into emulator-specific environment transports.
Usage: import from local CI emulator runners that execute in copied checkout containers.
Boundary: host-side changed-scope materialization and cleanup only; emulator argv projection stays
with the consuming runner.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.mcp_services import (
    resolve_required_services,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_fact_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.projection import governance_facts_env_bindings
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    materialize_changed_scope_governance_facts,
)

# ============================================================================
# Public API
# ============================================================================


@attrs.define(frozen=True, slots=False)
class LocalChangedScopeFacts:
    """Host-materialized changed-scope facts for a local hosted-CI emulator."""

    payload: Dict[str, object]
    payload_json: str
    manifest_rel: str
    env_bindings: Tuple[Tuple[str, str], ...]
    cleanup_paths: Tuple[Path, ...]
    required_mcp_services: Tuple[str, ...] = ()


def materialize_local_changed_scope_facts(
    root: Path,
    *,
    output_path: Path,
) -> LocalChangedScopeFacts:
    """Materialize local working-tree governance facts for one emulator run."""
    payload, manifest_rel = materialize_changed_scope_governance_facts(
        root,
        output_path=output_path,
        working_tree_scope=True,
        include_untracked=True,
    )
    return LocalChangedScopeFacts(
        payload=payload,
        payload_json=json.dumps(payload, sort_keys=True, separators=(',', ':')),
        manifest_rel=manifest_rel,
        env_bindings=governance_facts_env_bindings(governance_facts_manifest=manifest_rel),
        cleanup_paths=(Path(manifest_rel),),
        required_mcp_services=tuple(resolve_required_services(governance_fact_paths(payload))),
    )


def cleanup_local_changed_scope_files(*, root: Path, paths: Tuple[Path, ...]) -> None:
    """Remove host-side temporary changed-scope files created for an emulator run."""
    for rel_path in paths:
        try:
            path = root / rel_path
            if path.is_file():
                path.unlink()
        except OSError:
            continue
