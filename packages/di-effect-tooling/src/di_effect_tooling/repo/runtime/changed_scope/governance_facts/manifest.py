"""Governance-facts manifest materialization and loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

import di_effect_tooling.repo.runtime.skill_activation.model.contracts as activation_contracts_model
import di_effect_tooling.repo.runtime.skill_activation.model.payload as activation_payload_model
from di_effect_tooling.repo.control_plane.directives import load_active_command_plane_directive
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import ManifestBindingSpec
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import load_bound_manifest_payload
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import (
    materialize_bound_manifest_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    _normalize_governance_facts_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    build_governance_facts_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_fact_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_facts_control_plane_fields,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    resolve_governance_facts_manifest_path,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths

# ============================================================================
# Types and Constants
# ============================================================================

CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST = (
    Path('var') / 'tools' / 'control_plane' / 'cache' / 'active-governance-facts.json'
)

# ============================================================================
# Public API
# ============================================================================


def materialize_governance_facts_manifest(
    root: Path,
    *,
    paths: Sequence[object],
    activation_payload: Optional[Mapping[str, object]],
    output_path: Union[str, Path],
    directive_payload: Optional[Mapping[str, object]] = None,
) -> Tuple[Dict[str, object], str]:
    """Persist one governance-facts payload and return payload plus repo-relative path."""
    payload = build_governance_facts_payload(
        paths=paths,
        activation_payload=activation_payload,
        directive_payload=(
            directive_payload
            if directive_payload is not None
            else load_active_command_plane_directive(root)
        ),
    )
    return materialize_bound_manifest_payload(
        root,
        spec=governance_facts_manifest_spec(),
        payload=payload,
        output_path=output_path,
    )


def materialize_resolved_governance_facts_manifest(
    root: Path,
    *,
    paths: Sequence[object],
    output_path: Union[str, Path],
    enforce_repo_closure: Optional[bool] = None,
) -> Tuple[Dict[str, object], str]:
    """Validate scope contracts, resolve activation, and persist governance facts."""
    normalized_paths = normalize_paths(paths)
    issues = activation_contracts_model.collect_contract_issues(
        root,
        paths=normalized_paths,
        enforce_repo_closure=enforce_repo_closure,
    )
    if issues:
        raise ValueError('\n'.join(issues))
    return materialize_governance_facts_manifest(
        root,
        paths=normalized_paths,
        activation_payload=activation_payload_model.resolve_activation_payload(
            root,
            paths=normalized_paths,
        ),
        output_path=output_path,
    )


def load_governance_facts_payload(
    root: Path,
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Dict[str, object]]:
    """Load one optional governance-facts payload from explicit path or env."""
    return load_bound_manifest_payload(
        root,
        spec=governance_facts_manifest_spec(),
        manifest_path=manifest_path,
        env=env,
    )


def load_governance_fact_paths(
    root: Path,
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Tuple[str, ...]]:
    """Load normalized changed-scope paths from one optional governance-facts manifest."""
    payload = load_governance_facts_payload(root, manifest_path=manifest_path, env=env)
    if payload is None:
        return None
    return governance_fact_paths(payload)


def load_governance_facts_control_plane_facts(
    root: Path,
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Dict[str, object]]:
    """Load canonical control-plane facts from one optional governance-facts manifest."""
    payload = load_governance_facts_payload(root, manifest_path=manifest_path, env=env)
    if payload is None:
        return None
    return governance_facts_control_plane_fields(
        payload,
        governance_facts_source='governance_facts_manifest',
        activation_source='governance_facts_manifest',
        directive_source='governance_facts_manifest',
    )


def governance_facts_manifest_spec() -> ManifestBindingSpec:
    """Return the declared manifest-binding rules for governance facts."""
    return ManifestBindingSpec(
        resolve_default_path=default_governance_facts_manifest_path,
        normalize_payload=_normalize_governance_facts_payload,
    )


def default_governance_facts_manifest_path(
    root: Path,
    env: Optional[Mapping[str, str]],
) -> Optional[Path]:
    """Resolve the default governance-facts manifest path for one bound runtime env."""
    return resolve_governance_facts_manifest_path(root, env=env, require_file=False)
