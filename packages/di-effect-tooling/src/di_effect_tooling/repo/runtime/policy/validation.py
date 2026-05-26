"""Strict policy payload validation helpers.

Responsibility: validate and merge policy override payloads against TOML template shapes.
Usage: import public validation leaves from policy loading code.
Boundary: schema-shape validation only; policy file loading and resource IO stay in ``loading``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

# ============================================================================
# Types and Constants
# ============================================================================

_OPEN_MAP_PATHS = {
    ('files', 'disallowed'),
    ('recipes', 'service_map'),
    ('json', 'disallowed'),
    ('extension_allowlist',),
    ('lint', 'subdirs'),
    ('unattended_policy', 'expected'),
}

# ============================================================================
# Public API
# ============================================================================


def validate_like_template(
    value: object,
    template: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...] = (),
) -> None:
    """Validate payload value shape and types against one template value."""
    if isinstance(template, bool):
        _validate_bool_like_template(value, path_parts=path_parts, source=source)
        return

    if isinstance(template, int):
        _validate_int_like_template(value, path_parts=path_parts, source=source)
        return

    if isinstance(template, float):
        _validate_float_like_template(value, path_parts=path_parts, source=source)
        return

    if isinstance(template, str):
        _validate_str_like_template(value, path_parts=path_parts, source=source)
        return

    if isinstance(template, list):
        _validate_list_like_template(
            value,
            template,
            path_parts=path_parts,
            source=source,
            open_list_paths=open_list_paths,
        )
        return

    if isinstance(template, dict):
        _validate_mapping_like_template(
            value,
            template,
            path_parts=path_parts,
            source=source,
            open_list_paths=open_list_paths,
        )
        return

    if template is None:
        _validate_none_like_template(value, path_parts=path_parts, source=source)
        return

    _validate_runtime_type_match(value, template, path_parts=path_parts, source=source)


def merge_override_into_base(
    base: dict,
    override: dict,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    """Merge an override payload into base payload with strict key checks."""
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
            merge_override_into_base(
                base_value,
                override_value,
                path_parts=current_path,
                source=source,
            )
        else:
            base[key] = override_value


# ============================================================================
# Private Helpers
# ============================================================================


def _type_name(value: object) -> str:
    return type(value).__name__


def _dot_path(path_parts: tuple[str, ...]) -> str:
    return '.'.join(path_parts) if path_parts else '<root>'


def _validate_list_item_against_templates(
    item: object,
    templates: list,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> None:
    list_path = path_parts[:-1] if path_parts else path_parts
    if list_path in open_list_paths:
        for candidate in templates:
            if _matches_template_runtime_shape(item, candidate):
                return
        raise ValueError(f'{source} has invalid type at {_dot_path(path_parts)}')

    for candidate in templates:
        try:
            validate_like_template(
                item,
                candidate,
                path_parts=path_parts,
                source=source,
                open_list_paths=open_list_paths,
            )
        except (TypeError, ValueError):
            continue
        return
    raise ValueError(f'{source} has invalid type at {_dot_path(path_parts)}')


def _matches_template_runtime_shape(value: object, template: object) -> bool:
    if isinstance(template, bool):
        return isinstance(value, bool)
    if isinstance(template, int):
        return isinstance(value, int) and not isinstance(value, bool)
    if isinstance(template, float):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if isinstance(template, str):
        return isinstance(value, str)
    if isinstance(template, list):
        return isinstance(value, list)
    if isinstance(template, dict):
        return isinstance(value, dict)
    if template is None:
        return value is None
    return isinstance(value, type(template))


def _raise_type_mismatch(
    expected: str,
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> NoReturn:
    raise TypeError(
        f'{source} has invalid type at {_dot_path(path_parts)}: '
        f'expected {expected}, got {_type_name(value)}'
    )


def _validate_bool_like_template(
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if isinstance(value, bool):
        return
    _raise_type_mismatch('bool', value, path_parts=path_parts, source=source)


def _validate_int_like_template(
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if isinstance(value, int) and not isinstance(value, bool):
        return
    _raise_type_mismatch('int', value, path_parts=path_parts, source=source)


def _validate_float_like_template(
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return
    _raise_type_mismatch('float', value, path_parts=path_parts, source=source)


def _validate_str_like_template(
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if isinstance(value, str):
        return
    _raise_type_mismatch('str', value, path_parts=path_parts, source=source)


def _validate_list_like_template(
    value: object,
    template: list,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> None:
    if not isinstance(value, list):
        _raise_type_mismatch('list', value, path_parts=path_parts, source=source)
    if not template:
        return
    for index, item in enumerate(value):
        _validate_list_item_against_templates(
            item,
            template,
            path_parts=(*path_parts, str(index)),
            source=source,
            open_list_paths=open_list_paths,
        )


def _validate_mapping_like_template(
    value: object,
    template: dict,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> None:
    if not isinstance(value, dict):
        _raise_type_mismatch('table', value, path_parts=path_parts, source=source)
    if path_parts in _OPEN_MAP_PATHS:
        _validate_open_map_like_template(
            value,
            template,
            path_parts=path_parts,
            source=source,
            open_list_paths=open_list_paths,
        )
        return
    _validate_closed_map_like_template(
        value,
        template,
        path_parts=path_parts,
        source=source,
        open_list_paths=open_list_paths,
    )


def _validate_open_map_like_template(
    value: dict,
    template: dict,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> None:
    if not template:
        return
    templates = list(template.values())
    for key, mapped_value in value.items():
        key_path = (*path_parts, str(key))
        if _matches_template_candidates(
            mapped_value,
            templates,
            path_parts=key_path,
            source=source,
            open_list_paths=open_list_paths,
        ):
            continue
        raise ValueError(f'{source} has invalid type at {_dot_path(key_path)}')


def _matches_template_candidates(
    value: object,
    templates: list,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> bool:
    for candidate in templates:
        try:
            validate_like_template(
                value,
                candidate,
                path_parts=path_parts,
                source=source,
                open_list_paths=open_list_paths,
            )
        except (ValueError, TypeError):
            continue
        return True
    return False


def _validate_closed_map_like_template(
    value: dict,
    template: dict,
    *,
    path_parts: tuple[str, ...],
    source: str,
    open_list_paths: tuple[tuple[str, ...], ...],
) -> None:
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
        validate_like_template(
            value[key],
            template_value,
            path_parts=(*path_parts, str(key)),
            source=source,
            open_list_paths=open_list_paths,
        )


def _validate_none_like_template(
    value: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if value is None:
        return
    raise ValueError(
        f'{source} has invalid value at {_dot_path(path_parts)}: '
        f'expected None, got {_type_name(value)}'
    )


def _validate_runtime_type_match(
    value: object,
    template: object,
    *,
    path_parts: tuple[str, ...],
    source: str,
) -> None:
    if isinstance(value, type(template)):
        return
    raise TypeError(
        f'{source} has invalid type at {_dot_path(path_parts)}: '
        f'expected {_type_name(template)}, got {_type_name(value)}'
    )
