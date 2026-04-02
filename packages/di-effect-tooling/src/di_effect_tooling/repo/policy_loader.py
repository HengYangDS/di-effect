"""Shared TOML policy loading helpers.

Responsibility: Provide standard policy path resolution and TOML loading.
Usage: Import helpers from policy modules under di_effect_tooling.repo.*.
Boundary: File IO only; no CLI/environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from copy import deepcopy
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.resources import files
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_toml_policy_default',
    'load_toml_policy_override',
    'load_toml_pkgdata_profile_strict',
    'load_toml_policy_strict',
    'load_toml_policy',
    'normalize_rel_path',
    'resolve_policy_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OPEN_MAP_PATHS = {
    ('recipes', 'service_map'),
    ('json', 'disallowed'),
    ('extension_allowlist',),
    ('lint', 'subdirs'),
    ('unattended_policy', 'expected'),
}

# ============================================================================
# Public API
# ============================================================================


def normalize_rel_path(value: str) -> str:
    """Normalize a path token to POSIX relative form.

    Args:
        value (str): Raw path token.

    Returns:
        str: Normalized token.
    """
    token = value.replace('\\', '/').strip()
    if token.startswith('./'):
        token = token[2:]
    return token


def resolve_policy_path(*, env_key: str, default_rel: Path) -> Path:
    """Resolve policy path from env override or repository default.

    Args:
        env_key (str): Environment variable key for override.
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Path: Resolved policy path.
    """
    raw = os.environ.get(env_key, '').strip()
    if raw:
        configured = Path(raw).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (Path.cwd().resolve() / configured).resolve()

    return _resolve_default_policy_path(default_rel=default_rel)


def load_toml_policy_default(*, default_rel: Path) -> Optional[dict]:
    """Load default TOML policy payload from repository policy path.

    Args:
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    path = _resolve_default_policy_path(default_rel=default_rel)
    return _load_toml_file(path)


def load_toml_policy_override(*, env_key: str) -> Optional[dict]:
    """Load TOML policy payload only from an environment override path.

    Args:
        env_key (str): Environment variable key for override path.

    Returns:
        Optional[dict]: Parsed payload dict, or None when unset/missing/invalid.
    """
    raw = os.environ.get(env_key, '').strip()
    if not raw:
        return None
    configured = Path(raw).expanduser()
    if not configured.is_absolute():
        configured = Path.cwd().resolve() / configured
    return _load_toml_file(configured.resolve())


def load_toml_policy_strict(*, env_key: str, default_rel: Path) -> dict:
    """Load strict policy payload from default config and optional env override.

    The default policy file is mandatory and acts as the schema template.
    When an override is provided, it is merged on top of the default payload
    and must not introduce unknown keys or incompatible value types.

    Args:
        env_key (str): Environment variable key for optional override path.
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        dict: Fully resolved policy payload.

    Raises:
        ValueError: If override payload includes invalid value types.
    """
    default_path = _resolve_default_policy_path(default_rel=default_rel)
    try:
        default_payload = _load_toml_file_strict(
            default_path,
            label=f'default policy for {default_rel.as_posix()}',
        )

        raw = os.environ.get(env_key, '').strip()
        if not raw:
            return default_payload

        override_path = Path(raw).expanduser()
        if not override_path.is_absolute():
            override_path = Path.cwd().resolve() / override_path
        override_path = override_path.resolve()
        override_payload = _load_toml_file_strict(
            override_path,
            label=f'override policy from {env_key}',
        )

        merged_payload = deepcopy(default_payload)
        _merge_override_into_base(
            merged_payload,
            override_payload,
            path_parts=(),
            source=f'override policy from {env_key}',
        )
        _validate_like_template(
            merged_payload,
            default_payload,
            path_parts=(),
            source=f'override policy from {env_key}',
        )
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    return merged_payload


def load_toml_policy(*, env_key: str, default_rel: Path) -> Optional[dict]:
    """Load TOML policy payload from resolved path.

    Args:
        env_key (str): Environment variable key for override.
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    path = resolve_policy_path(env_key=env_key, default_rel=default_rel)
    return _load_toml_file(path)


def load_toml_pkgdata_profile_strict(
    *,
    package: str,
    pkgdata_rel: Tuple[str, ...],
    default_rel: Path,
    env_key: Optional[str] = None,
) -> dict:
    """Load one layered TOML profile from pkgdata baseline plus optional repo override.

    Packaged TOML is the cross-project product baseline. Tracked repo TOML is the collaboration-
    layer override. An explicit env override path, when provided, takes precedence over the repo
    path and is validated strictly.

    Args:
        package (str): Package name containing the baseline TOML resource.
        pkgdata_rel (Tuple[str, ...]): Resource path for the packaged baseline TOML.
        default_rel (Path): Repo-relative override path used when no env override is set.
        env_key (Optional[str]): Env key for an explicit override path.

    Returns:
        dict: Merged TOML payload.

    Raises:
        ValueError: If strict loading or shape validation fails.
    """
    try:
        default_payload = _load_toml_pkgdata_strict(
            package=package,
            rel_parts=pkgdata_rel,
            label='default pkgdata profile',
        )
        override_source = ''
        override_payload: Dict[object, object]
        raw = str(os.environ.get(str(env_key), '')).strip() if env_key else ''
        if raw:
            override_path = Path(raw).expanduser()
            if not override_path.is_absolute():
                override_path = Path.cwd().resolve() / override_path
            override_payload = _load_toml_file_strict(
                override_path.resolve(),
                label=f'override profile from {env_key}',
            )
            override_source = f'override profile from {env_key}'
        else:
            override_path = _resolve_default_policy_path(default_rel=default_rel)
            repo_override_payload = _load_toml_file(override_path)
            if repo_override_payload is None:
                return default_payload
            override_payload = repo_override_payload
            override_source = f'repo profile override {default_rel.as_posix()}'
        merged_payload = deepcopy(default_payload)
        _merge_override_into_base(
            merged_payload,
            override_payload,
            path_parts=(),
            source=override_source,
        )
        _validate_like_template(
            merged_payload,
            default_payload,
            path_parts=(),
            source=override_source,
        )
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    return merged_payload


def _require_string(raw: object, *, field: str, normalize_path: bool = False) -> str:
    """Return one required non-empty string field.

    Args:
        raw (object): Raw field payload.
        field (str): Field label for diagnostics.
        normalize_path (bool): Whether to normalize the value as a repo-relative path.

    Returns:
        str: Normalized string value.

    Raises:
        TypeError: If the input is not a string.
        ValueError: If the normalized value is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{field} must be non-empty')
    return token


def _require_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return one normalized tuple of strings from a TOML list field.

    Args:
        raw (object): Raw field payload.
        field (str): Field label for diagnostics.
        normalize_paths (bool): Whether to normalize values as repo-relative paths.

    Returns:
        Tuple[str, ...]: Normalized tuple of non-empty string values.

    Raises:
        TypeError: If the payload is not a list[str].
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _resolve_default_policy_path(*, default_rel: Path) -> Path:
    """Resolve a default policy path by walking up from current working directory.

    Args:
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Path: Existing policy path when found, else cwd-relative candidate.
    """
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents]:
        candidate = (base / default_rel).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / default_rel).resolve()


def _load_toml_file(path: Path) -> Optional[dict]:
    """Load TOML file as dict payload.

    Args:
        path (Path): TOML file path.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    if not path.is_file():
        return None
    try:
        content = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(content)
    except Exception:  # noqa: BLE001 - caller keeps module defaults on invalid policy files
        return None
    return payload if isinstance(payload, dict) else None


def _load_toml_file_strict(path: Path, *, label: str) -> dict:
    """Load TOML file and raise when missing/invalid.

    Args:
        path (Path): TOML file path.
        label (str): Source label included in error messages.

    Returns:
        dict: Parsed payload.

    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If TOML cannot be parsed.
        TypeError: If TOML root is not a table.
    """
    if not path.is_file():
        raise FileNotFoundError(f'{label} not found: {path}')
    try:
        content = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(content)
    except Exception as exc:
        raise ValueError(f'{label} is invalid TOML: {path}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'{label} must contain a TOML table root: {path}')
    return payload


def _load_toml_pkgdata_strict(*, package: str, rel_parts: Tuple[str, ...], label: str) -> dict:
    """Load one packaged TOML resource and raise when missing or invalid.

    Args:
        package (str): Package name containing the TOML resource.
        rel_parts (Tuple[str, ...]): Resource path relative to the package root.
        label (str): Source label included in error messages.

    Returns:
        dict: Parsed TOML payload.

    Raises:
        FileNotFoundError: If the packaged resource does not exist.
        ValueError: If the resource content is not valid TOML.
        TypeError: If the TOML root is not a table.
    """
    resource_name = '/'.join(rel_parts)
    resource = files(package)
    for part in rel_parts:
        resource = resource.joinpath(part)
    try:
        content = resource.read_text(encoding='utf-8')
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'{label} not found: {package}:{resource_name}') from exc
    try:
        payload = tomllib.loads(content)
    except Exception as exc:
        raise ValueError(f'{label} is invalid TOML: {package}:{resource_name}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'{label} must contain a TOML table root: {package}:{resource_name}')
    return payload


def _type_name(value: object) -> str:
    """Return a compact type name.

    Args:
        value (object): Value whose runtime type name should be rendered.

    Returns:
        str: Compact runtime type name.
    """
    return type(value).__name__


def _dot_path(path_parts: Tuple[str, ...]) -> str:
    """Render dotted key path.

    Args:
        path_parts (Tuple[str, ...]): Dotted key path parts.

    Returns:
        str: Rendered dotted key path.
    """
    return '.'.join(path_parts) if path_parts else '<root>'


def _validate_list_item_against_templates(
    item: object,
    templates: list,
    *,
    path_parts: Tuple[str, ...],
    source: str,
) -> None:
    """Validate one list item against the available template candidates.

    Args:
        item (object): Candidate list item.
        templates (list): Template candidates accepted for the list item.
        path_parts (Tuple[str, ...]): Dotted key path parts.
        source (str): Source label for diagnostics.

    Raises:
        ValueError: If no template candidate accepts the item.
    """
    for candidate in templates:
        try:
            _validate_like_template(
                item,
                candidate,
                path_parts=path_parts,
                source=source,
            )
        except (TypeError, ValueError):
            continue
        return
    raise ValueError(f'{source} has invalid type at {_dot_path(path_parts)}')


def _validate_like_template(  # noqa: C901, PLR0911, PLR0912
    value: object,
    template: object,
    *,
    path_parts: Tuple[str, ...],
    source: str,
) -> None:
    """Validate payload value shape/types against template value.

    Args:
        value (object): Candidate payload value.
        template (object): Template value from default policy.
        path_parts (Tuple[str, ...]): Dotted key path parts.
        source (str): Source label for diagnostics.

    Raises:
        ValueError: If keys are missing/unknown.
        TypeError: If value types mismatch.
    """
    # Bool is a subclass of int: validate bool before int.
    if isinstance(template, bool):
        if not isinstance(value, bool):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected bool, got {_type_name(value)}'
            )
        return

    if isinstance(template, int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected int, got {_type_name(value)}'
            )
        return

    if isinstance(template, float):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected float, got {_type_name(value)}'
            )
        return

    if isinstance(template, str):
        if not isinstance(value, str):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected str, got {_type_name(value)}'
            )
        return

    if isinstance(template, list):
        if not isinstance(value, list):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected list, got {_type_name(value)}'
            )
        if not template:
            return
        for index, item in enumerate(value):
            _validate_list_item_against_templates(
                item,
                template,
                path_parts=(*path_parts, str(index)),
                source=source,
            )
        return

    if isinstance(template, dict):
        if not isinstance(value, dict):
            raise TypeError(
                f'{source} has invalid type at {_dot_path(path_parts)}: '
                f'expected table, got {_type_name(value)}'
            )
        if path_parts in _OPEN_MAP_PATHS:
            if not template:
                return
            templates = list(template.values())
            for key, mapped_value in value.items():
                key_path = (*path_parts, str(key))
                matched = False
                for candidate in templates:
                    try:
                        _validate_like_template(
                            mapped_value,
                            candidate,
                            path_parts=key_path,
                            source=source,
                        )
                    except (ValueError, TypeError):
                        continue
                    matched = True
                    break
                if not matched:
                    raise ValueError(f'{source} has invalid type at {_dot_path(key_path)}')
            return
        missing_keys = [key for key in template if key not in value]
        if missing_keys:
            raise ValueError(
                f'{source} missing required keys at {_dot_path(path_parts)}: '
                + ', '.join(sorted(missing_keys))
            )
        unknown_keys = [key for key in value if key not in template]
        if unknown_keys:
            raise ValueError(
                f'{source} has unknown keys at {_dot_path(path_parts)}: '
                + ', '.join(sorted(unknown_keys))
            )
        for key, template_value in template.items():
            _validate_like_template(
                value[key],
                template_value,
                path_parts=(*path_parts, str(key)),
                source=source,
            )
        return

    if template is None:
        if value is not None:
            raise ValueError(
                f'{source} has invalid value at {_dot_path(path_parts)}: '
                f'expected None, got {_type_name(value)}'
            )
        return

    if not isinstance(value, type(template)):
        raise TypeError(
            f'{source} has invalid type at {_dot_path(path_parts)}: '
            f'expected {_type_name(template)}, got {_type_name(value)}'
        )


def _merge_override_into_base(
    base: dict,
    override: dict,
    *,
    path_parts: Tuple[str, ...],
    source: str,
) -> None:
    """Merge override payload into base payload with strict key checks.

    Args:
        base (dict): Mutable base payload.
        override (dict): Override payload.
        path_parts (Tuple[str, ...]): Dotted key path parts.
        source (str): Source label for diagnostics.

    Raises:
        ValueError: If override introduces unknown keys.
        TypeError: If override breaks required table types.
    """
    for key, override_value in override.items():
        key_str = str(key)
        if key not in base:
            raise ValueError(f'{source} has unknown key at {_dot_path((*path_parts, key_str))}')
        current_path = (*path_parts, key_str)
        base_value = base[key]
        if isinstance(base_value, dict):
            if not isinstance(override_value, dict):
                raise TypeError(f'{source} must keep table at {_dot_path(current_path)}')
            if current_path in _OPEN_MAP_PATHS:
                base[key] = override_value
                continue
            _merge_override_into_base(
                base_value,
                override_value,
                path_parts=current_path,
                source=source,
            )
        else:
            base[key] = override_value
