"""Resource-pack source management helpers.

Responsibility: list and register external or local resource-pack sources.
Usage: import from resource tooling scripts that operate on `pack-sources.toml`.
Boundary: source-file mutation only; pack cataloging stays outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.resource.packs.payloads import write_resource_payload
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PACK_SOURCES_DEFAULT = Path('resources/pack-sources.toml')
PACK_SOURCES_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def run_resource_sources_list(args: RuntimeNamespace) -> int:
    """Execute the pack sources listing workflow."""
    root = repo_root()
    sources_path = resolve_repo_path(root, str(args.path or PACK_SOURCES_DEFAULT))
    if not sources_path.exists():
        emit_line(f'Pack sources file not found: {sources_path}')
        return 1
    payload = mapping_or_empty(load_toml_mapping(sources_path))
    sources = mapping_sequence(payload.get('sources'))
    if not sources:
        emit_line('No pack sources defined.')
        return 0
    emit_line(f'Pack sources ({len(sources)}):')
    for source in sources:
        name = source.get('name', '-')
        root_path = source.get('root', '-')
        mode = source.get('mode', 'local')
        trust = source.get('trust', 'unknown')
        readonly = ' (readonly)' if source.get('readonly') else ''
        emit_line(f'  - {name}: {root_path} [mode={mode}, trust={trust}]{readonly}')
    return 0


def run_resource_sources_add(args: RuntimeNamespace) -> int:
    """Execute the pack sources addition workflow."""
    root = repo_root()
    sources_path = resolve_repo_path(root, str(args.path or PACK_SOURCES_DEFAULT))
    payload = (
        mapping_or_empty(load_toml_mapping(sources_path))
        if sources_path.exists()
        else {'schema_version': PACK_SOURCES_SCHEMA_VERSION, 'sources': []}
    )
    sources = mapping_sequence(payload.get('sources'))
    root_arg = str(args.root)
    name = str(args.name or Path(root_arg).name)
    for source in sources:
        if source.get('name') == name or source.get('root') == root_arg:
            emit_line(f'Source already exists: {name} ({root_arg})')
            return 1
    new_source: Dict[str, object] = {
        'name': name,
        'root': root_arg,
    }
    if args.mode:
        new_source['mode'] = args.mode
    if args.trust:
        new_source['trust'] = args.trust
    if args.readonly is not None:
        new_source['readonly'] = bool(args.readonly)
    if args.notes:
        new_source['notes'] = args.notes

    sources.append(new_source)
    payload['sources'] = sources
    write_resource_payload(sources_path, payload)
    emit_line(f'Added pack source: {name} -> {root_arg}')
    return 0
