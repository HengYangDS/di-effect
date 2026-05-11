"""CLI inventory build helpers.

Responsibility: Build normalized CLI inventory entries from the command-plane registry and explicit
public roots, then filter them by repo targets.
Usage: Import from sync/check scripts and focused tests.
Boundary: Inventory entry construction and target selection only; source-path resolution, cache, and
docstring parsing live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.command_plane_projection import resolve_command_plane_source_path
from di_effect_tooling.cli.metadata.inventory.cache import _finalize_docstring_cache
from di_effect_tooling.cli.metadata.inventory.cache import _resolve_docstring_cache
from di_effect_tooling.cli.metadata.inventory.docstrings import module_docstring
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.cli.metadata.inventory.modules import iter_cli_module_specs
from di_effect_tooling.cli.metadata.inventory.modules import resolve_cli_module_path
from di_effect_tooling.repo.layout.packages import CLI_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_group_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)

# ============================================================================
# Public API
# ============================================================================


def build_cli_inventory(root: Path) -> List[CliEntry]:
    """Build sorted CLI inventory entries for docs and runtime checks."""
    cache_ctx = _resolve_docstring_cache(root)
    entries: List[CliEntry] = []
    _append_command_plane_entries(entries, root, cache_ctx)
    _append_extra_entries(entries, root, cache_ctx)
    _append_doctor_entries(entries, root, cache_ctx)
    _finalize_docstring_cache(cache_ctx)
    entries.sort(key=lambda item: item.command)
    return entries


def filter_cli_inventory_entries(
    entries: List[CliEntry],
    root: Path,
    paths: List[Path],
) -> List[CliEntry]:
    """Filter CLI inventory entries by repo path targets."""
    targets, include_cli_package, include_registry = _normalize_targets(root, paths)
    if include_registry:
        return entries
    if not targets and not include_cli_package:
        return entries
    return [
        entry
        for entry in entries
        if _entry_matches_targets(entry, targets, include_cli_package=include_cli_package)
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _append_doctor_entries(entries: List[CliEntry], root: Path, cache_ctx: Optional[dict]) -> None:
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor' / '__main__.py'
    if not doctor_path.exists():
        return
    purpose = module_docstring(doctor_path, cache_ctx=cache_ctx)
    entries.append(
        CliEntry(
            command=build_command_plane_group_text('doctor'),
            purpose=purpose,
            source='di_effect_cli.doctor',
        )
    )
    entries.append(
        CliEntry(
            command=f'{COMMAND_PLANE_PUBLIC_ENTRYPOINT} init',
            purpose='Scaffold CLI config, plugins, and completions.',
            source='di_effect_cli.doctor',
        )
    )


def _append_extra_entries(entries: List[CliEntry], root: Path, cache_ctx: Optional[dict]) -> None:
    existing = {entry.command for entry in entries}
    for spec in iter_cli_module_specs():
        entry = _entry_from_module(root, spec, cache_ctx)
        if entry is None or entry.command in existing:
            continue
        entries.append(entry)
        existing.add(entry.command)


def _append_command_plane_entries(
    entries: List[CliEntry],
    root: Path,
    cache_ctx: Optional[dict],
) -> None:
    existing = {entry.command for entry in entries}
    for spec in iter_command_plane_command_specs():
        entry = _entry_from_command_plane_spec(root, spec, cache_ctx)
        if entry is None or entry.command in existing:
            continue
        entries.append(entry)
        existing.add(entry.command)


def _entry_from_command_plane_spec(
    root: Path,
    spec: CommandPlaneCommandSpec,
    cache_ctx: Optional[dict],
) -> Optional[CliEntry]:
    source_path = _resolve_command_plane_spec_path(
        root,
        spec.module,
    )
    purpose_path = _resolve_command_plane_spec_path(
        root,
        spec.docstring_module,
    )
    if source_path is None or purpose_path is None:
        return None
    purpose = module_docstring(purpose_path, cache_ctx=cache_ctx) or spec.help
    source = format_path(source_path, root)
    return CliEntry(
        command=spec.command,
        purpose=purpose,
        source=source,
        example=spec.safe_example,
    )


def _entry_from_module(
    root: Path,
    spec: Dict[str, str],
    cache_ctx: Optional[dict],
) -> Optional[CliEntry]:
    module = spec.get('module')
    if not module:
        return None
    doc_module = spec.get('doc_module') or module
    doc_path = resolve_cli_module_path(root, doc_module)
    if doc_path is None:
        return None
    purpose = module_docstring(doc_path, cache_ctx=cache_ctx)
    source = format_path(doc_path, root)
    command_plane_spec = _resolve_command_plane_spec_for_inventory_module(module)
    command = spec.get('command') or (
        command_plane_spec.command if command_plane_spec is not None else ''
    )
    if not command:
        return None
    return CliEntry(command=command, purpose=purpose, source=source)


def _resolve_command_plane_spec_path(root: Path, *modules: str) -> Optional[Path]:
    for module in modules:
        path = resolve_command_plane_source_path(root, module)
        if path is not None:
            return path
    return None


def _resolve_command_plane_spec_for_inventory_module(
    module: str,
) -> Optional[CommandPlaneCommandSpec]:
    token = str(module or '').strip()
    if not token:
        return None
    for candidate in _module_command_plane_candidates(token):
        spec = resolve_command_plane_command_spec_for_module(candidate)
        if spec is not None:
            return spec
    return None


def _module_command_plane_candidates(module: str) -> List[str]:
    candidates = [module]
    if not module.endswith('.__main__'):
        candidates.append(f'{module}.__main__')
    return candidates


def _normalize_targets(root: Path, paths: List[Path]) -> Tuple[List[Tuple[str, bool]], bool, bool]:
    targets: List[Tuple[str, bool]] = []
    include_cli_package = False
    include_registry = False
    root_resolved = root.resolve()
    for raw in paths:
        normalized = str(raw or '').strip().replace('\\', '/').lstrip('./')
        if not normalized:
            continue
        path = raw.expanduser() if raw.is_absolute() else root_resolved / normalized
        try:
            resolved = path.resolve()
            rel = resolved.relative_to(root_resolved).as_posix()
        except (OSError, ValueError):
            continue
        include_registry = include_registry or _is_command_plane_registry_target(rel)
        include_cli_package = include_cli_package or rel.startswith('packages/di-effect-cli/')
        is_dir = path.is_dir() if path.exists() else normalized.endswith('/')
        targets.append((rel.rstrip('/') + '/', True) if is_dir else (rel, False))
    return targets, include_cli_package, include_registry


def _is_command_plane_registry_target(rel: str) -> bool:
    normalized = str(rel or '').strip().replace('\\', '/').lstrip('./')
    extension_dir = CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.as_posix().rstrip('/') + '/'
    return normalized in {
        CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH.as_posix(),
        CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix(),
    } or normalized.startswith(extension_dir)


def _entry_matches_targets(
    entry: CliEntry,
    targets: List[Tuple[str, bool]],
    *,
    include_cli_package: bool,
) -> bool:
    if entry.source == 'di_effect_cli.doctor':
        return include_cli_package
    entry_paths = _entry_match_paths(entry)
    for target, is_dir in targets:
        if is_dir and any(path.startswith(target) for path in entry_paths):
            return True
        if not is_dir and target in entry_paths:
            return True
    return False


def _entry_match_paths(entry: CliEntry) -> Tuple[str, ...]:
    normalized = str(entry.source or '').strip().replace('\\', '/')
    return (normalized,) if normalized else ()
