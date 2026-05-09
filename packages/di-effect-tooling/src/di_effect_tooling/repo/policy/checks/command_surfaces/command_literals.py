"""Command literals policy helpers.

Responsibility: Load scan scope and literal patterns from policy TOML.
Usage: Import constants in command literal checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Pattern
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

COMMAND_LITERALS_POLICY_ENV = 'DI_EFFECT_COMMAND_LITERALS_POLICY_PATH'
COMMAND_LITERALS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/command_literals.toml')
COMMAND_LITERALS_POLICY_PATH = COMMAND_LITERALS_POLICY_DEFAULT_PATH.as_posix()
COMMAND_LITERALS_SCAN_SUFFIXES: Tuple[str, ...]
COMMAND_LITERALS_SCAN_EXACT_PATHS: Tuple[str, ...]
COMMAND_LITERALS_ALLOWED_PATHS: Tuple[str, ...]
COMMAND_LITERALS_KEY_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...]
COMMAND_LITERALS_PATH_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...]
COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT: str
COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES: Tuple[Tuple[str, ...], ...]
COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS: Tuple[str, ...]
COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS: Tuple[str, ...]
COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS: Tuple[Tuple[str, Pattern[str], str], ...]
COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS: Tuple[str, ...]
COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS: Tuple[Tuple[str, Pattern[str], str], ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _compile_patterns(
    raw: object,
) -> Tuple[Tuple[str, Pattern[str]], ...]:
    """Compile labeled regex patterns."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        row = _string_key_mapping(item, label='pattern row')
        label = row.get('label')
        regex = row.get('regex')
        if not isinstance(label, str) or not isinstance(regex, str):
            raise TypeError('pattern rows must contain label:str and regex:str')
        label_token = label.strip()
        regex_token = regex.strip()
        if not label_token or not regex_token:
            raise ValueError('pattern row label/regex must be non-empty')
        compiled = re.compile(regex_token)
        rows.append((label_token, compiled))
    return tuple(rows)


def _compile_guided_patterns(
    raw: object,
) -> Tuple[Tuple[str, Pattern[str], str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        row = _string_key_mapping(item, label='guided pattern row')
        label = row.get('label')
        regex = row.get('regex')
        guidance = row.get('guidance')
        if (
            not isinstance(label, str)
            or not isinstance(regex, str)
            or not isinstance(guidance, str)
        ):
            raise TypeError('pattern rows must contain label:str, regex:str, and guidance:str')
        label_token = label.strip()
        regex_token = regex.strip()
        guidance_token = guidance.strip()
        if not label_token or not regex_token or not guidance_token:
            raise ValueError('pattern row label/regex/guidance must be non-empty')
        rows.append((label_token, re.compile(regex_token), guidance_token))
    return tuple(rows)


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = payload['scan']
    bind_string_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('COMMAND_LITERALS_SCAN_SUFFIXES', 'suffixes'),),
    )
    bind_path_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(
            ('COMMAND_LITERALS_SCAN_EXACT_PATHS', 'exact_paths'),
            ('COMMAND_LITERALS_ALLOWED_PATHS', 'allowed_paths'),
        ),
    )

    patterns = payload['patterns']
    module_globals['COMMAND_LITERALS_KEY_PATTERNS'] = _compile_patterns(patterns['key'])
    module_globals['COMMAND_LITERALS_PATH_PATTERNS'] = _compile_patterns(patterns['path'])

    command_plane = payload['command_plane']
    if not isinstance(command_plane, dict):
        raise TypeError('command_plane must be a table')
    if 'entrypoint' in command_plane:
        raise ValueError(
            'command_plane.entrypoint is derived from command-plane registry constants; '
            'remove it from policy TOML'
        )
    module_globals['COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT'] = COMMAND_PLANE_PUBLIC_ENTRYPOINT
    module_globals['COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES'] = _require_nested_strings(
        command_plane,
        'allowed_prebuilt_prefixes',
    )
    bind_path_tuple_fields(
        module_globals,
        command_plane,
        section='command_plane',
        bindings=(
            ('COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS', 'validated_paths'),
            (
                'COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS',
                'noncanonical_validated_paths',
            ),
            (
                'COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS',
                'derived_text_validated_paths',
            ),
        ),
    )
    module_globals['COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS'] = (
        _compile_guided_patterns(command_plane['noncanonical_patterns'])
    )
    module_globals['COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS'] = (
        _compile_guided_patterns(command_plane['derived_text_patterns'])
    )


def _require_nested_strings(
    item: Mapping[str, object],
    field: str,
) -> Tuple[Tuple[str, ...], ...]:
    raw = item.get(field)
    if not isinstance(raw, list):
        raise TypeError(f'{field} must be a list')
    rows: List[Tuple[str, ...]] = []
    for index, row in enumerate(raw):
        if not isinstance(row, list):
            raise TypeError(f'{field}[{index}] must be a list')
        tokens = []
        for nested_index, value in enumerate(row):
            if not isinstance(value, str):
                raise TypeError(f'{field}[{index}][{nested_index}] must be a string')
            token = value.strip()
            if not token:
                raise ValueError(f'{field}[{index}][{nested_index}] must be non-empty')
            tokens.append(token)
        if not tokens:
            raise ValueError(f'{field}[{index}] must be non-empty')
        rows.append(tuple(tokens))
    return tuple(rows)


def _string_key_mapping(raw: object, *, label: str) -> Dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {label} dict, got {type(raw).__name__}')
    parsed: Dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'{label} keys must be strings')
        parsed[key] = value
    return parsed


def _default_policy_values() -> Dict[str, object]:
    values: Dict[str, object] = {}
    _apply_payload(
        values,
        load_toml_policy_strict(
            env_key=COMMAND_LITERALS_POLICY_ENV,
            default_rel=COMMAND_LITERALS_POLICY_DEFAULT_PATH,
        ),
    )
    return values


# ============================================================================
# Module State
# ============================================================================

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'COMMAND_LITERALS_SCAN_SUFFIXES',
    'COMMAND_LITERALS_SCAN_EXACT_PATHS',
    'COMMAND_LITERALS_ALLOWED_PATHS',
    'COMMAND_LITERALS_KEY_PATTERNS',
    'COMMAND_LITERALS_PATH_PATTERNS',
    'COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT',
    'COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES',
    'COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS',
    'COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS',
    'COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS',
    'COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS',
    'COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS',
)
_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_default_policy_values,
)
