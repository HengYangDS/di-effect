"""Resource catalog generation control.

Responsibility: orchestrate resource registry and lock payload generation from pack contents.
Usage: import from resource pack mutation helpers or package-owned resource CLI surfaces.
Boundary: workflow control only; pack loading, entry parsing, and artifact rendering are delegated.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from attrs import frozen

import di_effect_cli.resources.catalog.generation.defaults as defaults
from di_effect_cli.resources.catalog.artifacts import build_pack_sources_payload
from di_effect_cli.resources.catalog.artifacts import build_resource_lock_payload
from di_effect_cli.resources.catalog.artifacts import build_resource_registry_payload
from di_effect_cli.resources.catalog.artifacts import load_generated_at
from di_effect_cli.resources.catalog.artifacts import render_catalog_payload
from di_effect_cli.resources.catalog.generation.entries import collect_pack_entries
from di_effect_cli.resources.catalog.generation.packs import PackSpec
from di_effect_cli.resources.catalog.generation.packs import load_pack_specs
from di_effect_cli.resources.catalog.generation.packs import require_str
from di_effect_cli.resources.catalog.sync import CatalogArtifact
from di_effect_cli.resources.catalog.sync import sync_catalog_artifacts
from di_effect_cli.resources.reporting import emit_line
from di_effect_cli.resources.roots import resolve_under_root
from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.runtime.time import format_utc_timestamp

# ============================================================================
# Types and Constants
# ============================================================================


@frozen(slots=True, kw_only=True)
class RegistryRequest:
    """Inputs of one registry and lock generation or check."""

    packs_root: str
    registry: str
    lock: str
    release: str
    check: bool


# ============================================================================
# Public API
# ============================================================================


def run_registry(root: Path, request: RegistryRequest, *, clock: Clock | None = None) -> int:
    """Generate the resource registry and lock under one root, or check the tracked files."""
    packs_root = resolve_under_root(root, request.packs_root)
    registry_path = resolve_under_root(root, request.registry)
    lock_path = resolve_under_root(root, request.lock)

    packs, pack_errors = load_pack_specs(packs_root)
    if pack_errors:
        _emit_error_block("Resource pack load errors:", pack_errors)
        return 1

    entries, pack_versions, errors = _collect_registry_data(packs, registry_path)
    if errors:
        _emit_error_block("Resource registry errors detected:", errors)
        return 1

    active_clock = system_clock() if clock is None else clock
    registry_generated_at = format_utc_timestamp(active_clock.utc_now())
    lock_generated_at = registry_generated_at
    if request.check:
        registry_generated_at = load_generated_at(registry_path) or registry_generated_at
        lock_generated_at = load_generated_at(lock_path) or lock_generated_at

    registry_payload = build_resource_registry_payload(
        entries,
        generated_at=registry_generated_at,
        schema_version=defaults.DEFAULT_SCHEMA_VERSION,
    )
    lock_payload = build_resource_lock_payload(
        entries,
        pack_versions,
        release=require_str(request.release, "release"),
        generated_at=lock_generated_at,
        schema_version=defaults.DEFAULT_SCHEMA_VERSION,
    )
    lock_payload["sources"] = build_pack_sources_payload(packs_root, packs, root)

    return sync_catalog_artifacts(
        [
            CatalogArtifact("registry", registry_path, render_catalog_payload(registry_payload)),
            CatalogArtifact("lock", lock_path, render_catalog_payload(lock_payload)),
        ],
        check=request.check,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_registry_data(
    packs: list[PackSpec],
    registry_path: Path,
) -> tuple[list[dict], dict[str, str], list[str]]:
    errors: list[str] = []
    entries: list[dict] = []
    pack_versions: dict[str, str] = {}
    seen_uris: set[str] = set()
    for pack in packs:
        registry_error = _validate_manifest_registry(pack, registry_path)
        if registry_error:
            errors.append(registry_error)
        version_error = _register_pack_version(pack, pack_versions)
        if version_error:
            errors.append(version_error)
        pack_entries, pack_entry_errors = collect_pack_entries(pack)
        errors.extend(pack_entry_errors)
        _append_entries(pack_entries, entries, seen_uris, errors)
    return entries, pack_versions, errors


def _validate_manifest_registry(pack: PackSpec, registry_path: Path) -> str | None:
    if pack.registry is None:
        return None
    declared = (pack.root_path / pack.registry).resolve()
    if declared != registry_path:
        return (
            f"{pack.name}: manifest registry {declared} does not match "
            f"output registry {registry_path}"
        )
    return None


def _register_pack_version(pack: PackSpec, pack_versions: dict[str, str]) -> str | None:
    existing = pack_versions.get(pack.name)
    if existing and existing != pack.version:
        return f"pack version mismatch for {pack.name}"
    pack_versions[pack.name] = pack.version
    return None


def _append_entries(
    pack_entries: list[dict],
    entries: list[dict],
    seen_uris: set[str],
    errors: list[str],
) -> None:
    for entry in pack_entries:
        uri = entry["uri"]
        if uri in seen_uris:
            errors.append(f"duplicate resource uri: {uri}")
            continue
        seen_uris.add(uri)
        entries.append(entry)


def _emit_error_block(title: str, errors: list[str]) -> None:
    emit_line(title)
    for error in errors:
        emit_line(f"- {error}")
