"""Resource location check.

Responsibility: validate resource placement and registry coverage under one project root.
Usage: register ``main`` as the ``locations`` command, or call the check from workflows.
Boundary: read-only scan; registry generation and pack mutation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.resources.cli.entry import ProjectRoot
from di_effect_cli.resources.governance import LocationRules
from di_effect_cli.resources.governance import load_resource_rules
from di_effect_cli.resources.reporting import emit_check_error
from di_effect_cli.resources.reporting import emit_issue_check_outcome
from di_effect_cli.resources.roots import resolve_root
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.resources.index import ResourceRegistry

# ============================================================================
# Public API
# ============================================================================


def run_resource_locations_check(root: Path) -> int:
    """Check that every resource file under one root sits in a pack and is registered."""
    try:
        rules = load_resource_rules(root).locations
    except ValueError as exc:
        emit_check_error("Resource locations", reason=str(exc))
        return 1
    try:
        registered = _load_registry_entries(root, rules)
    except FileNotFoundError as exc:
        emit_check_error(
            "Resource locations",
            reason=f"resource registry not found: {exc}",
        )
        return 1
    errors: list[str] = []
    packs_prefix = rules.packs_root.as_posix() + "/"

    for path in _iter_resource_files(root, rules):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if any(rel.startswith(prefix) for prefix in rules.allowed_non_pack_prefixes):
            continue
        if rel.startswith(packs_prefix):
            pack, pack_path = _split_pack_rel(rel, rules)
            if not pack or not pack_path:
                errors.append(f"{rel} missing pack-relative path")
                continue
            if (pack, pack_path) not in registered:
                errors.append(f"{rel} not registered in resources/registry/resources.json")
            continue
        errors.append(f"{rel} outside resources/packs (move into a resource pack)")

    return emit_issue_check_outcome(
        "Resource locations",
        issues=errors,
        hint=(
            "move resources into resources/packs/<pack>/<type>/... and register them "
            "in resources/registry/resources.json"
        ),
        issue_title="Placement issues",
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_registry_entries(root: Path, rules: LocationRules) -> set[tuple[str, str]]:
    """Return the registered pack and path pairs of the root's registry."""
    registry_path = root / rules.registry_path
    if not registry_path.exists():
        raise FileNotFoundError(rules.registry_path.as_posix())
    registry = ResourceRegistry.load_json(str(registry_path))
    entries: set[tuple[str, str]] = set()
    for entry in registry.entries():
        if not entry.pack or not entry.path:
            continue
        entries.add((entry.pack, entry.path))
    return entries


def _iter_resource_files(root: Path, rules: LocationRules) -> list[Path]:
    """Return the resource files under one root in path order."""
    return sorted(
        iter_repo_paths_by_suffix(root, suffixes=rules.suffixes),
        key=lambda path: path.as_posix(),
    )


def _split_pack_rel(rel: str, rules: LocationRules) -> tuple[str, str]:
    """Split one path under the packs root into its pack and pack-relative path."""
    rel_path = Path(rel)
    pack_rel = rel_path.relative_to(rules.packs_root)
    parts = pack_rel.parts
    if len(parts) < rules.min_pack_parts:
        return parts[0] if parts else "", ""
    pack = parts[0]
    pack_path = Path(*parts[1:]).as_posix()
    return pack, pack_path


# ============================================================================
# Main
# ============================================================================


def main(*, project_root: ProjectRoot = None) -> int:
    """Validate resource placement and registry coverage."""
    return run_resource_locations_check(resolve_root(project_root))
