"""Command-plane registry manifest loading helpers.

Responsibility: read the CLI-owned command registry manifest into shared registry models.
Usage: import from catalog loaders that need immutable command-plane specs.
Boundary: manifest parsing and validation only; registry data authority lives under di-effect-cli.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

from .model.command_spec import CommandPlaneCommandSpec
from .model.constants import COMMAND_PLANE_PUBLIC_ENTRYPOINT
from .model.group_spec import CommandPlaneGroupSpec
from .model.guidance import ChangedScopeGuidanceSpec

# ============================================================================
# Types and Constants
# ============================================================================

CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH = Path('packages') / 'di-effect-cli'
CLI_COMMAND_PLANE_REGISTRY_CATALOG_REL_PATH = (
    CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH
    / 'src'
    / 'di_effect_cli'
    / 'command_plane'
    / 'registry'
    / 'catalog.py'
)
CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH = (
    CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH
    / 'src'
    / 'di_effect_cli'
    / 'pkgdata'
    / 'command_plane'
    / 'registry'
    / 'catalog.json'
)
CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH = (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.parent / 'extensions'
)
_MANIFEST_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def resolve_cli_command_plane_registry_manifest_path() -> Path:
    """Return the CLI-owned command-plane registry manifest path for this checkout."""
    for candidate_root in _candidate_repo_roots():
        candidate = candidate_root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH
        if candidate.is_file():
            return candidate
    message = f'missing CLI-owned command-plane registry manifest: {CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()}'
    raise FileNotFoundError(message)


def iter_cli_command_plane_registry_payload_paths() -> Tuple[Path, ...]:
    """Return manifest and extension payload files that define public commands."""
    manifest_path = resolve_cli_command_plane_registry_manifest_path()
    paths = [manifest_path]
    extension_dir = manifest_path.parent / 'extensions'
    if extension_dir.is_dir():
        paths.extend(sorted(extension_dir.glob('*.json')))
    return tuple(paths)


def load_command_plane_registry_payloads(
    path: Path,
) -> Tuple[Tuple[Path, Mapping[str, object]], ...]:
    """Load one registry manifest and extension JSON payload set once."""
    return _load_command_plane_registry_payloads_cached(_resolved_path(path))


def clear_command_plane_registry_payload_cache() -> None:
    """Clear cached command-plane registry payloads for tests and in-process refreshes."""
    _load_command_plane_registry_payloads_cached.cache_clear()


def load_command_plane_manifest(
    path: Path,
) -> Tuple[Tuple[CommandPlaneGroupSpec, ...], Tuple[CommandPlaneCommandSpec, ...]]:
    """Load command-plane group and command specs from one registry manifest."""
    payload_entries = load_command_plane_registry_payloads(path)
    manifest_path, payload = payload_entries[0]
    _validate_manifest_payload(manifest_path, payload)
    group_rows = _require_mapping_list(payload, 'groups')
    command_defaults = _optional_mapping(payload, 'command_defaults')
    command_rows = _command_rows_from_payload(payload, command_defaults)
    for extension_path, extension_payload in payload_entries[1:]:
        _validate_extension_payload(extension_path, extension_payload)
        extension_defaults = _merge_mapping(
            command_defaults,
            _optional_mapping(extension_payload, 'command_defaults'),
        )
        group_rows = group_rows + _optional_mapping_list(extension_payload, 'groups')
        command_rows = command_rows + _command_rows_from_payload(
            extension_payload,
            extension_defaults,
        )
    groups = tuple(_group_spec_from_mapping(item) for item in group_rows)
    _validate_unique_group_specs(groups)
    commands = tuple(_command_spec_from_mapping(item) for item in command_rows)
    return groups, commands


def validate_command_plane_command_specs(
    specs: Iterable[CommandPlaneCommandSpec],
) -> Tuple[CommandPlaneCommandSpec, ...]:
    """Return validated immutable command-plane specs."""
    validated = tuple(specs)
    _validate_unique_command_specs(validated)
    for spec in validated:
        _validate_command_callable_binding(spec)
        _validate_changed_scope_contract(spec)
    return validated


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_repo_roots() -> Tuple[Path, ...]:
    candidates = []
    for start in (Path.cwd(), Path(__file__).resolve()):
        for candidate in (start, *start.parents):
            if candidate in candidates:
                continue
            candidates.append(candidate)
    return tuple(candidates)


def _resolved_path(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


@lru_cache(maxsize=8)
def _load_command_plane_registry_payloads_cached(
    path: Path,
) -> Tuple[Tuple[Path, Mapping[str, object]], ...]:
    payloads = [(path, _load_manifest_payload(path))]
    extension_dir = path.parent / 'extensions'
    if extension_dir.is_dir():
        for extension_path in sorted(extension_dir.glob('*.json')):
            payloads.append((extension_path, _load_extension_payload(extension_path)))
    return tuple(payloads)


def _load_manifest_payload(path: Path) -> Mapping[str, object]:
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, ValueError) as exc:
        message = f'invalid command-plane registry manifest {path.as_posix()}: {exc}'
        raise ValueError(message) from exc
    version = payload.get('version')
    if version != _MANIFEST_VERSION:
        message = f'unsupported command-plane registry manifest version: {version!r}'
        raise ValueError(message)
    return payload


def _validate_manifest_payload(path: Path, payload: Mapping[str, object]) -> None:
    _ = path
    authority = _require_string(payload, 'authority')
    expected = CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()
    if authority != expected:
        message = (
            f'command-plane registry manifest authority must be {expected!r}, got {authority!r}'
        )
        raise ValueError(message)
    public_entrypoint = _require_string(payload, 'public_entrypoint')
    if public_entrypoint != COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        message = f'command-plane registry manifest public_entrypoint must be {COMMAND_PLANE_PUBLIC_ENTRYPOINT!r}, got {public_entrypoint!r}'
        raise ValueError(message)


def _load_extension_payload(path: Path) -> Mapping[str, object]:
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, ValueError) as exc:
        message = f'invalid command-plane registry extension {path.as_posix()}: {exc}'
        raise ValueError(message) from exc
    version = payload.get('version')
    if version != _MANIFEST_VERSION:
        message = f'unsupported command-plane registry extension version: {version!r}'
        raise ValueError(message)
    return payload


def _validate_extension_payload(path: Path, payload: Mapping[str, object]) -> None:
    authority = _require_string(payload, 'authority')
    try:
        relative = path.relative_to(_repo_root_for_manifest_path(path)).as_posix()
    except ValueError:
        relative = path.as_posix()
    if authority != relative:
        message = (
            f'command-plane registry extension authority must be {relative!r}, got {authority!r}'
        )
        raise ValueError(message)


def _repo_root_for_manifest_path(path: Path) -> Path:
    normalized = path.resolve()
    for candidate_root in _candidate_repo_roots():
        try:
            normalized.relative_to(candidate_root)
        except ValueError:
            continue
        if (candidate_root / CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH).is_file():
            return candidate_root
    return normalized.parent


def _group_spec_from_mapping(item: Mapping[str, object]) -> CommandPlaneGroupSpec:
    return CommandPlaneGroupSpec(
        path=_require_string_tuple(item, 'path'),
        help=_require_string(item, 'help'),
    )


def _command_spec_from_mapping(item: Mapping[str, object]) -> CommandPlaneCommandSpec:
    path = _require_string_tuple(item, 'path')
    return CommandPlaneCommandSpec(
        path=path,
        module=_require_string(item, 'module'),
        help=_require_string(item, 'help'),
        kind=_require_string(item, 'kind'),
        load_module=_require_string(item, 'load_module'),
        prefix=_require_string_tuple(item, 'prefix'),
        app_attr=_require_string(item, 'app_attr'),
        callable_attr=_require_string(item, 'callable_attr'),
        doc_module=_require_string(item, 'doc_module'),
        tool_id=_optional_string(item, 'tool_id') or '.'.join(path),
        example=_require_string(item, 'example'),
        changed_scope_guidance=_optional_guidance_spec(item.get('changed_scope_guidance')),
        bound_module_aliases=_require_string_tuple(item, 'bound_module_aliases'),
    )


def _optional_guidance_spec(raw: object) -> Optional[ChangedScopeGuidanceSpec]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise TypeError('changed_scope_guidance must be an object or null')
    item = cast(Mapping[str, object], raw)
    return ChangedScopeGuidanceSpec(
        label=_require_string(item, 'label'),
        command_regex=_require_string(item, 'command_regex'),
        explicit_scope_regexes=_require_string_tuple(item, 'explicit_scope_regexes'),
        source_keys=_require_string_tuple(item, 'source_keys'),
        source_resolution_order=_require_string_tuple(item, 'source_resolution_order'),
        source_conflict_sets=_require_string_tuple_tuple(item, 'source_conflict_sets'),
        public_options=_require_string_tuple(item, 'public_options'),
        subject=_require_string(item, 'subject'),
        allow_frontloaded_scope=_require_bool(item, 'allow_frontloaded_scope'),
        publishes_governance_facts_manifest_authority=_require_bool(
            item,
            'publishes_governance_facts_manifest_authority',
        ),
    )


def _require_mapping_list(
    payload: Mapping[str, object], field: str
) -> Tuple[Mapping[str, object], ...]:
    raw = payload.get(field)
    if not isinstance(raw, list):
        raise TypeError(f'{field} must be a list')
    rows = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TypeError(f'{field}[{index}] must be an object')
        rows.append(cast(Mapping[str, object], item))
    return tuple(rows)


def _command_rows_from_payload(
    payload: Mapping[str, object],
    defaults: Mapping[str, object],
) -> Tuple[Mapping[str, object], ...]:
    return tuple(
        _merge_mapping(defaults, item) for item in _require_mapping_list(payload, 'commands')
    )


def _optional_mapping_list(
    payload: Mapping[str, object], field: str
) -> Tuple[Mapping[str, object], ...]:
    if field not in payload:
        return ()
    return _require_mapping_list(payload, field)


def _optional_mapping(payload: Mapping[str, object], field: str) -> Mapping[str, object]:
    if field not in payload:
        return {}
    value = payload.get(field)
    if not isinstance(value, dict):
        raise TypeError(f'{field} must be an object')
    return cast(Mapping[str, object], value)


def _merge_mapping(
    base: Mapping[str, object],
    override: Mapping[str, object],
) -> Mapping[str, object]:
    merged = dict(base)
    merged.update(override)
    return merged


def _require_string(item: Mapping[str, object], field: str) -> str:
    value = item.get(field)
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    return value


def _optional_string(item: Mapping[str, object], field: str) -> str:
    value = item.get(field)
    if value is None:
        return ''
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    return value


def _require_bool(item: Mapping[str, object], field: str) -> bool:
    value = item.get(field)
    if type(value) is not bool:
        raise TypeError(f'{field} must be a bool')
    return value


def _require_string_tuple(item: Mapping[str, object], field: str) -> Tuple[str, ...]:
    raw = item.get(field)
    if not isinstance(raw, list):
        raise TypeError(f'{field} must be a list')
    values = []
    for index, value in enumerate(raw):
        if not isinstance(value, str):
            raise TypeError(f'{field}[{index}] must be a string')
        values.append(value)
    return tuple(values)


def _require_string_tuple_tuple(
    item: Mapping[str, object], field: str
) -> Tuple[Tuple[str, ...], ...]:
    raw = item.get(field)
    if not isinstance(raw, list):
        raise TypeError(f'{field} must be a list')
    groups = []
    for index, value in enumerate(raw):
        if not isinstance(value, list):
            raise TypeError(f'{field}[{index}] must be a list')
        group = []
        for nested_index, nested_value in enumerate(value):
            if not isinstance(nested_value, str):
                raise TypeError(f'{field}[{index}][{nested_index}] must be a string')
            group.append(nested_value)
        groups.append(tuple(group))
    return tuple(groups)


def _validate_unique_command_specs(specs: Tuple[CommandPlaneCommandSpec, ...]) -> None:
    paths = {}
    tool_ids = {}
    for spec in specs:
        previous_path_owner = paths.get(spec.path)
        if previous_path_owner is not None:
            message = f'duplicate command-plane path {spec.path!r}: {previous_path_owner} and {spec.module}'
            raise ValueError(message)
        paths[spec.path] = spec.module
        if not spec.tool_id:
            continue
        previous_tool_owner = tool_ids.get(spec.tool_id)
        if previous_tool_owner is not None:
            message = f'duplicate command-plane tool id {spec.tool_id!r}: {previous_tool_owner} and {spec.module}'
            raise ValueError(message)
        tool_ids[spec.tool_id] = spec.module


def _validate_unique_group_specs(specs: Tuple[CommandPlaneGroupSpec, ...]) -> None:
    paths = {}
    for spec in specs:
        previous_owner = paths.get(spec.path)
        if previous_owner is not None:
            message = f'duplicate command-plane group path {spec.path!r}: {previous_owner} and {spec.help}'
            raise ValueError(message)
        paths[spec.path] = spec.help


def _validate_changed_scope_contract(spec: CommandPlaneCommandSpec) -> None:
    guidance = getattr(spec, 'changed_scope_guidance', None)
    if guidance is None:
        return
    source_keys = guidance.normalized_source_keys
    if (
        guidance.allow_frontloaded_scope
        or guidance.publishes_governance_facts_manifest_authority
        or 'governance_facts_manifest' in source_keys
    ):
        return
    surface = spec.tool_id or '.'.join(spec.path)
    message = (
        'changed-scope execution contracts must publish governance_facts_manifest authority '
        f'or explicitly front-load scope: {surface}'
    )
    raise ValueError(message)


def _validate_command_callable_binding(spec: CommandPlaneCommandSpec) -> None:
    if str(spec.callable_attr or '').strip() != 'CLI_CHECK':
        return
    surface = spec.tool_id or '.'.join(spec.path)
    message = (
        f'command-plane registry bindings must target canonical module main callables: {surface}'
    )
    raise ValueError(message)
