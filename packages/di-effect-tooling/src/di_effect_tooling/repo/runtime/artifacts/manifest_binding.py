"""Declarative manifest-binding kernels for frontloaded fact artifacts.

Responsibility: resolve optional manifest bindings, load normalized payloads, and materialize
canonical JSON mapping artifacts from one declared spec.
Usage: declare one `ManifestBindingSpec` in runtime lanes that bind canonical fact manifests such
as skill activation or governance facts.
Boundary: generic manifest-binding mechanics only; domain payload construction and projection stay
in caller modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.paths.strings import relative_posix_path
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output

from .loading import load_artifact_mapping

# ============================================================================
# Types and Constants
# ============================================================================

ManifestPathResolver = Callable[[Path, Optional[Mapping[str, str]]], Optional[Path]]
ManifestPayloadNormalizer = Callable[[Mapping[str, object]], Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ManifestBindingSpec:
    """Declarative rules for one canonical bound-manifest payload."""

    resolve_default_path: ManifestPathResolver
    normalize_payload: ManifestPayloadNormalizer
    indent: Optional[int] = 2
    ensure_ascii: bool = True
    sort_keys: bool = True
    ensure_parent: bool = True


def resolve_bound_manifest_path(
    root: Path,
    *,
    spec: ManifestBindingSpec,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Path]:
    """Resolve one optional bound manifest path from explicit input or one declared default."""
    if manifest_path is None:
        return spec.resolve_default_path(root, env)
    raw_manifest = str(manifest_path or '').strip()
    if not raw_manifest:
        return None
    candidate = Path(raw_manifest)
    return candidate if candidate.is_absolute() else (root / candidate)


def load_bound_manifest_payload(
    root: Path,
    *,
    spec: ManifestBindingSpec,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Dict[str, object]]:
    """Load one optional bound manifest payload through one declared spec."""
    resolved_path = resolve_bound_manifest_path(
        root,
        spec=spec,
        manifest_path=manifest_path,
        env=env,
    )
    if resolved_path is None:
        return None
    raw_payload = load_artifact_mapping(resolved_path)
    if not raw_payload:
        return None
    try:
        return spec.normalize_payload(raw_payload)
    except (TypeError, ValueError):
        return None


def materialize_bound_manifest_payload(
    root: Path,
    *,
    spec: ManifestBindingSpec,
    payload: Mapping[str, object],
    output_path: Union[str, Path],
) -> Tuple[Dict[str, object], str]:
    """Persist one canonical bound manifest payload through one declared spec."""
    normalized_payload = dict(payload)
    manifest_path = write_json_mapping_output(
        root,
        output_path,
        normalized_payload,
        indent=spec.indent,
        ensure_ascii=spec.ensure_ascii,
        sort_keys=spec.sort_keys,
        ensure_parent=spec.ensure_parent,
    )
    return normalized_payload, relative_posix_path(root, manifest_path)
