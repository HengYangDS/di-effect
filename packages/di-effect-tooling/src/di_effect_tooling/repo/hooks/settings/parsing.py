"""Hook settings parsing primitives.

Responsibility: parse and validate the canonical hook operator env payload.
Usage: imported by concrete hook settings readers and hint helpers.
Boundary: parsing only; public semantic accessors live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.hooks.settings.model import HOOKS_ENV

# ============================================================================
# Types and Constants
# ============================================================================

HOOK_KEYS: Sequence[str] = (
    'runtime',
    'commit',
    'push',
)
RUNTIME_CHOICES: Sequence[str] = ('auto', 'host', 'docker')
PRE_COMMIT_PROOF_CHOICES: Sequence[str] = ('fast', 'full', 'full-root')
PRE_PUSH_MODE_CHOICES: Sequence[str] = (
    'standard',
    'hardened',
    'strict',
    'standard/branch',
    'hardened/branch',
    'strict/branch',
    'skip',
)

# ============================================================================
# Public API
# ============================================================================


def hook_choice(
    values: Mapping[str, str],
    key: str,
    *,
    default: str,
    choices: Sequence[str],
) -> str:
    """Return one validated enum value from the canonical hook switch."""
    normalized_choices = tuple(str(choice or '').strip().lower() for choice in choices)
    candidate = values.get(normalize_key(key), str(default)).strip().lower()
    if candidate in normalized_choices:
        return candidate
    fallback = str(default or '').strip().lower()
    if fallback in normalized_choices:
        return fallback
    return normalized_choices[0] if normalized_choices else ''


def normalize_key(key: str) -> str:
    """Return one normalized hook key."""
    return str(key or '').strip().lower().replace('_', '-')


def resolve_pre_push_mode(mode: str) -> Tuple[str, bool, bool]:
    """Split one validated pre-push mode into proof, branch bypass, and skip flags."""
    normalized = str(mode or '').strip().lower()
    if normalized == 'skip':
        return ('standard', False, True)
    if normalized.endswith('/branch'):
        return (normalized.split('/', 1)[0], True, False)
    return (normalized, False, False)


def hook_values(env: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """Return normalized hook key/value items."""
    source = os.environ if env is None else env
    raw = str(source.get(HOOKS_ENV, '') or '').strip()
    if not raw:
        return {}
    allowed = {normalize_key(key) for key in HOOK_KEYS}
    values: Dict[str, str] = {}
    for segment in raw.replace(';', ',').split(','):
        item = segment.strip()
        if not item or '=' not in item:
            continue
        key, value = item.split('=', 1)
        normalized_key = normalize_key(key)
        if normalized_key in allowed:
            values[normalized_key] = str(value or '').strip().lower()
    return values
