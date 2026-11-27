"""Resource-pack source management helpers.

Responsibility: list and register external or local resource-pack sources.
Usage: import from resource commands that operate on `pack-sources.toml`.
Boundary: source-file mutation only; pack cataloging stays outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from attrs import frozen

from di_effect_cli.resources.packs.payloads import write_resource_payload
from di_effect_cli.resources.reporting import emit_line
from di_effect_cli.resources.roots import resolve_under_root
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

PACK_SOURCES_DEFAULT = Path("resources/pack-sources.toml")
PACK_SOURCES_SCHEMA_VERSION = 1


@frozen(slots=True, kw_only=True)
class SourceAddRequest:
    """Inputs of one pack source registration; ``source_root`` is the pack root to add."""

    source_root: str
    name: str | None
    path: str | None
    mode: str | None
    trust: str | None
    readonly: bool | None
    notes: str | None


# ============================================================================
# Public API
# ============================================================================


def run_resource_sources_list(root: Path, *, path: str | None) -> int:
    """List the pack sources declared in the sources file under the root."""
    sources_path = resolve_under_root(root, path or PACK_SOURCES_DEFAULT)
    if not sources_path.exists():
        emit_line(f"Pack sources file not found: {sources_path}")
        return 1
    sources = _source_records(load_toml_mapping(sources_path))
    if not sources:
        emit_line("No pack sources defined.")
        return 0
    emit_line(f"Pack sources ({len(sources)}):")
    for source in sources:
        name = source.get("name", "-")
        root_path = source.get("root", "-")
        mode = source.get("mode", "local")
        trust = source.get("trust", "unknown")
        readonly = " (readonly)" if source.get("readonly") else ""
        emit_line(f"  - {name}: {root_path} [mode={mode}, trust={trust}]{readonly}")
    return 0


def run_resource_sources_add(root: Path, request: SourceAddRequest) -> int:
    """Register one pack source in the sources file under the root."""
    sources_path = resolve_under_root(root, request.path or PACK_SOURCES_DEFAULT)
    payload: dict[str, object] = (
        dict(load_toml_mapping(sources_path))
        if sources_path.exists()
        else {"schema_version": PACK_SOURCES_SCHEMA_VERSION, "sources": []}
    )
    sources = _source_records(payload)
    root_arg = str(request.source_root)
    name = str(request.name or Path(root_arg).name)
    for source in sources:
        if source.get("name") == name or source.get("root") == root_arg:
            emit_line(f"Source already exists: {name} ({root_arg})")
            return 1
    new_source: dict[str, object] = {
        "name": name,
        "root": root_arg,
    }
    if request.mode:
        new_source["mode"] = request.mode
    if request.trust:
        new_source["trust"] = request.trust
    if request.readonly is not None:
        new_source["readonly"] = bool(request.readonly)
    if request.notes:
        new_source["notes"] = request.notes

    sources.append(new_source)
    payload["sources"] = sources
    write_resource_payload(sources_path, payload)
    emit_line(f"Added pack source: {name} -> {root_arg}")
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _source_records(payload: dict) -> list[dict[str, object]]:
    """Return the source tables of one pack-sources payload."""
    sources = payload.get("sources")
    if not isinstance(sources, (list, tuple)):
        return []
    return [dict(source) for source in sources if isinstance(source, dict)]
