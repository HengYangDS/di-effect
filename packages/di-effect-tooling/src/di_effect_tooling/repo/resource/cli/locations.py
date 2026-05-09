"""Validate resource placement and registry coverage."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Set
from typing import Tuple
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.resources.index import ResourceRegistry
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.resource.governance import RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES
from di_effect_tooling.repo.resource.governance import RESOURCE_LOCATION_MIN_PACK_PARTS
from di_effect_tooling.repo.resource.governance import RESOURCE_LOCATION_PACKS_ROOT
from di_effect_tooling.repo.resource.governance import RESOURCE_LOCATION_REGISTRY_PATH
from di_effect_tooling.repo.resource.governance import RESOURCE_LOCATION_SUFFIXES
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Private Helpers
# ============================================================================


def _load_registry_entries(root: Path) -> Set[Tuple[str, str]]:
    registry_path = root / RESOURCE_LOCATION_REGISTRY_PATH
    if not registry_path.exists():
        raise FileNotFoundError(RESOURCE_LOCATION_REGISTRY_PATH.as_posix())
    registry = ResourceRegistry.load_json(str(registry_path))
    entries: Set[Tuple[str, str]] = set()
    for entry in registry.entries():
        if not entry.pack or not entry.path:
            continue
        entries.add((entry.pack, entry.path))
    return entries


def _is_allowed_non_pack(rel: str) -> bool:
    return any(rel.startswith(prefix) for prefix in RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES)


def _iter_resource_files(root: Path) -> List[Path]:
    return sorted(
        iter_repo_paths_by_suffix(root, suffixes=RESOURCE_LOCATION_SUFFIXES),
        key=lambda path: path.as_posix(),
    )


def _split_pack_rel(rel: str) -> Tuple[str, str]:
    rel_path = Path(rel)
    pack_rel = rel_path.relative_to(RESOURCE_LOCATION_PACKS_ROOT)
    parts = pack_rel.parts
    if len(parts) < RESOURCE_LOCATION_MIN_PACK_PARTS:
        return parts[0] if parts else '', ''
    pack = parts[0]
    pack_path = Path(*parts[1:]).as_posix()
    return pack, pack_path


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    try:
        registered = _load_registry_entries(root)
    except FileNotFoundError as exc:
        emit_check_error(
            'Resource locations',
            reason=f'resource registry not found: {exc}',
        )
        return 1
    errors: List[str] = []
    packs_prefix = RESOURCE_LOCATION_PACKS_ROOT.as_posix() + '/'

    for path in _iter_resource_files(root):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_allowed_non_pack(rel):
            continue
        if rel.startswith(packs_prefix):
            pack, pack_path = _split_pack_rel(rel)
            if not pack or not pack_path:
                errors.append(f'{rel} missing pack-relative path')
                continue
            if (pack, pack_path) not in registered:
                errors.append(f'{rel} not registered in resources/registry/resources.json')
            continue
        errors.append(f'{rel} outside resources/packs (move into a resource pack)')

    return emit_issue_check_outcome(
        'Resource locations',
        issues=errors,
        hint='move resources into resources/packs/<pack>/<type>/... and register them in resources/registry/resources.json',
        issue_title='Placement issues',
    )
