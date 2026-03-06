"""Script literals policy helpers.

Responsibility: Load scan scope and literal patterns from policy TOML.
Usage: Import constants in script literal checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SCRIPT_LITERALS_ALLOWED_PATHS',
    'SCRIPT_LITERALS_KEY_PATTERNS',
    'SCRIPT_LITERALS_PATH_PATTERNS',
    'SCRIPT_LITERALS_POLICY_DEFAULT_PATH',
    'SCRIPT_LITERALS_POLICY_ENV',
    'SCRIPT_LITERALS_POLICY_PATH',
    'SCRIPT_LITERALS_SCAN_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_LITERALS_POLICY_ENV = 'DI_EFFECT_SCRIPT_LITERALS_POLICY_PATH'
SCRIPT_LITERALS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/script_literals.toml')
SCRIPT_LITERALS_POLICY_PATH = SCRIPT_LITERALS_POLICY_DEFAULT_PATH.as_posix()


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Raw list-like payload.
        normalize_paths (bool): Normalize entries as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _compile_patterns(
    raw: object,
) -> Tuple[Tuple[str, Pattern[str]], ...]:
    """Compile labeled regex patterns.

    Args:
        raw (object): Raw array-of-table payload with ``label`` and ``regex``.

    Returns:
        Tuple[Tuple[str, Pattern[str]], ...]: Compiled labeled patterns.

    Raises:
        TypeError: If rows have invalid structure or value types.
        ValueError: If any ``label`` or ``regex`` is empty.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        label = item['label']
        regex = item['regex']
        if not isinstance(label, str) or not isinstance(regex, str):
            raise TypeError('pattern rows must contain label:str and regex:str')
        label_token = label.strip()
        regex_token = regex.strip()
        if not label_token or not regex_token:
            raise ValueError('pattern row label/regex must be non-empty')
        compiled = re.compile(regex_token)
        rows.append((label_token, compiled))
    return tuple(rows)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SCRIPT_LITERALS_SCAN_SUFFIXES  # noqa: PLW0603
    global SCRIPT_LITERALS_ALLOWED_PATHS  # noqa: PLW0603
    global SCRIPT_LITERALS_KEY_PATTERNS  # noqa: PLW0603
    global SCRIPT_LITERALS_PATH_PATTERNS  # noqa: PLW0603

    scan = payload['scan']
    SCRIPT_LITERALS_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    SCRIPT_LITERALS_ALLOWED_PATHS = _as_string_tuple(
        scan['allowed_paths'],
        normalize_paths=True,
    )

    patterns = payload['patterns']
    SCRIPT_LITERALS_KEY_PATTERNS = _compile_patterns(patterns['key'])
    SCRIPT_LITERALS_PATH_PATTERNS = _compile_patterns(patterns['path'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SCRIPT_LITERALS_POLICY_ENV,
    default_rel=SCRIPT_LITERALS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
