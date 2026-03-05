"""Validate SQL/DDB script placement and registry coverage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.resources.registry import ResourceRegistry
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_SCRIPT_MIN_PACK_PARTS
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_SCRIPT_PACKS_ROOT
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_SCRIPT_REGISTRY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_SCRIPT_SUFFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _load_registry_entries(root: Path) -> Set[Tuple[str, str]]:
    """Load registry entries."""
    registry_path = (root / RESOURCE_SCRIPT_REGISTRY_PATH).resolve()
    if not registry_path.exists():
        emit_line(f'Resource registry not found: {registry_path}')
        raise FileNotFoundError(str(registry_path))
    registry = ResourceRegistry.load_json(str(registry_path))
    entries: Set[Tuple[str, str]] = set()
    for entry in registry.entries():
        if not entry.pack or not entry.path:
            continue
        entries.add((entry.pack, entry.path))
    return entries


def _is_allowed_non_pack(rel: str) -> bool:
    """Return whether allowed non pack."""
    return any(rel.startswith(prefix) for prefix in RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES)


def _iter_scripts(root: Path) -> List[Path]:
    """Iterate scripts."""
    return iter_repo_paths_by_suffix(root, suffixes=RESOURCE_SCRIPT_SUFFIXES)


def _split_pack_rel(rel: str) -> Tuple[str, str]:
    """Split pack rel."""
    rel_path = Path(rel)
    pack_rel = rel_path.relative_to(RESOURCE_SCRIPT_PACKS_ROOT)
    parts = pack_rel.parts
    if len(parts) < RESOURCE_SCRIPT_MIN_PACK_PARTS:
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
    except FileNotFoundError:
        return 1
    errors: List[str] = []
    packs_prefix = RESOURCE_SCRIPT_PACKS_ROOT.as_posix() + '/'

    for path in _iter_scripts(root):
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

    if errors:
        emit_line('Resource script location errors:')
        for error in errors:
            emit_line(f'- {error}')
        return 1

    emit_line('Resource script location check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
