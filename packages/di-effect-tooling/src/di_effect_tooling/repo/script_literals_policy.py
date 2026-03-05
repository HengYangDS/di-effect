"""Script literals policy helpers.

Responsibility: Load scan scope and literal patterns from policy TOML.
Usage: Import constants in script literal checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy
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

_DEFAULT_SCAN_SUFFIXES = (
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.toml',
    '.json',
    '.yml',
    '.yaml',
)
_DEFAULT_ALLOWED_PATHS = (
    'resources/registry/resources.json',
    'scripts/checks/check_script_literals.py',
)
_DEFAULT_KEY_PATTERNS = (
    ('sql dot path key', r'\bsql\.path\b'),
    ('ddb script dot path key', r'\bddb\.script\.path\b'),
)
_DEFAULT_PATH_PATTERNS = (
    ('sql script path', r'(?<![A-Za-z0-9_])sql[\\/][^\s"\'`]+\.sql'),
    ('ddb script path', r'(?<![A-Za-z0-9_])ddb[\\/][^\s"\'`]+\.dos'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object, *, fallback: Sequence[str], normalize_paths: bool = False
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Raw list-like payload.
        fallback (Sequence[str]): Default tuple when parsing fails.
        normalize_paths (bool): Normalize entries as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _compile_patterns(
    raw: object,
    *,
    fallback: Sequence[Tuple[str, str]],
) -> Tuple[Tuple[str, Pattern[str]], ...]:
    """Compile labeled regex patterns.

    Args:
        raw (object): Raw array-of-table payload with ``label`` and ``regex``.
        fallback (Sequence[Tuple[str, str]]): Default labeled regex patterns.

    Returns:
        Tuple[Tuple[str, Pattern[str]], ...]: Compiled labeled patterns.
    """
    rows = []
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            label = item.get('label')
            regex = item.get('regex')
            if not isinstance(label, str) or not isinstance(regex, str):
                continue
            label_token = label.strip()
            regex_token = regex.strip()
            if not label_token or not regex_token:
                continue
            try:
                compiled = re.compile(regex_token)
            except re.error:
                continue
            rows.append((label_token, compiled))
    if rows:
        return tuple(rows)
    return tuple((label, re.compile(pattern)) for label, pattern in fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SCRIPT_LITERALS_SCAN_SUFFIXES  # noqa: PLW0603
    global SCRIPT_LITERALS_ALLOWED_PATHS  # noqa: PLW0603
    global SCRIPT_LITERALS_KEY_PATTERNS  # noqa: PLW0603
    global SCRIPT_LITERALS_PATH_PATTERNS  # noqa: PLW0603

    scan = payload.get('scan')
    if isinstance(scan, dict):
        SCRIPT_LITERALS_SCAN_SUFFIXES = _as_string_tuple(
            scan.get('suffixes'),
            fallback=_DEFAULT_SCAN_SUFFIXES,
        )
        SCRIPT_LITERALS_ALLOWED_PATHS = _as_string_tuple(
            scan.get('allowed_paths'),
            fallback=_DEFAULT_ALLOWED_PATHS,
            normalize_paths=True,
        )

    patterns = payload.get('patterns')
    if isinstance(patterns, dict):
        SCRIPT_LITERALS_KEY_PATTERNS = _compile_patterns(
            patterns.get('key'),
            fallback=_DEFAULT_KEY_PATTERNS,
        )
        SCRIPT_LITERALS_PATH_PATTERNS = _compile_patterns(
            patterns.get('path'),
            fallback=_DEFAULT_PATH_PATTERNS,
        )


# ============================================================================
# Module State
# ============================================================================

SCRIPT_LITERALS_SCAN_SUFFIXES = tuple(_DEFAULT_SCAN_SUFFIXES)
SCRIPT_LITERALS_ALLOWED_PATHS = tuple(_DEFAULT_ALLOWED_PATHS)
SCRIPT_LITERALS_KEY_PATTERNS = tuple(
    (label, re.compile(pattern)) for label, pattern in _DEFAULT_KEY_PATTERNS
)
SCRIPT_LITERALS_PATH_PATTERNS = tuple(
    (label, re.compile(pattern)) for label, pattern in _DEFAULT_PATH_PATTERNS
)

_POLICY_PAYLOAD = load_toml_policy(
    env_key=SCRIPT_LITERALS_POLICY_ENV,
    default_rel=SCRIPT_LITERALS_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
