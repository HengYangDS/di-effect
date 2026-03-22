"""DocOS rollout planning helpers.

Responsibility: Provide reusable rollout defaults and batch-selection helpers.
Usage: Import from DocOS rollout/check orchestration entrypoints.
Boundary: Pure planning/configuration logic only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Iterable
from typing import List

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOCOS_DEFAULT_BATCHES',
    'coerce_string_list',
    'merge_rollout_defaults',
    'select_rollout_batches',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOCOS_DEFAULT_BATCHES = (
    'batch-00',
    'batch-01',
    'batch-02',
    'batch-03',
    'batch-04',
    'batch-05',
    'batch-06',
)

# ============================================================================
# Public API
# ============================================================================


def merge_rollout_defaults(
    args: Any,
    root: Path,
    *,
    defaults_path: str,
    section: str = 'docos_rollout',
) -> Any:
    """Merge repo-local rollout defaults into an argument object.

    Args:
        args (object): Mutable argument namespace/object.
        root (Path): Repository root.
        defaults_path (str): Repo-relative TOML defaults path.
        section (str): TOML section name.

    Returns:
        object: The same mutated argument object.
    """
    defaults_file = root / defaults_path
    if not defaults_file.is_file():
        defaults_file = Path(defaults_path)
    if defaults_file.is_file():
        content = read_text(defaults_file, encoding='utf-8-sig')
        payload = tomllib.loads(content)
        data = payload.get(section, {}) if isinstance(payload, dict) else {}
    else:
        data = {}
    for key, value in data.items():
        if not hasattr(args, key):
            continue
        current = getattr(args, key)
        if key == 'quality_root' and current in (None, ''):
            setattr(args, key, value)
            continue
        if current is not None:
            continue
        setattr(args, key, value)
    if hasattr(args, 'zone_roots'):
        zone_roots = getattr(args, 'zone_roots', None)
        if zone_roots in (None, ''):
            args.zone_roots = ['docs', 'rules', 'skills', 'openspec']
    return args


def coerce_string_list(value: object) -> List[str]:
    """Normalize rollout config values into a list of strings."""
    if value in (None, ''):
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Iterable):
        return [str(item) for item in value if str(item)]
    return [str(value)]


def select_rollout_batches(
    start: str,
    end: str,
    *,
    batches: Iterable[str] = DOCOS_DEFAULT_BATCHES,
) -> List[str]:
    """Return the inclusive slice of rollout batches from ``start`` to ``end``."""
    sequence = list(batches)
    start_index = sequence.index(start)
    end_index = sequence.index(end)
    if start_index > end_index:
        raise ValueError(f'invalid batch range: {start}..{end}')
    return sequence[start_index : end_index + 1]
