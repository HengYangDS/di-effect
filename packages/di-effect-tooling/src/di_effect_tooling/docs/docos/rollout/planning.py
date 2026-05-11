"""DocOS rollout planning helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DOCOS_DEFAULT_BATCHES = (
    'baseline',
    'plan',
    'control-plane',
    'scaffold',
    'quality',
    'rebalance',
    'cleanup',
)

# ============================================================================
# Public API
# ============================================================================


def merge_rollout_defaults(
    args: DynamicValue,
    root: Path,
    *,
    defaults_path: str,
    section: str = 'docos_rollout',
) -> object:
    """Merge repo-local rollout defaults into an argument namespace."""
    defaults_file = root / defaults_path
    if not defaults_file.is_file():
        defaults_file = Path(defaults_path)
    data = {}
    if defaults_file.is_file():
        payload = load_optional_toml_mapping(defaults_file, encoding='utf-8')
        data = mapping_or_empty(payload.get(section))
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
    if hasattr(args, 'zone_roots') and getattr(args, 'zone_roots', None) in (None, ''):
        args.zone_roots = ['docs', 'rules', 'skills', 'openspec']
    return args


def coerce_string_list(value: object) -> List[str]:
    """Normalize a scalar or iterable config value into strings."""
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
    """Return the inclusive rollout batch range."""
    sequence = list(batches)
    start_index = sequence.index(start)
    end_index = sequence.index(end)
    if start_index > end_index:
        raise ValueError(f'invalid batch range: {start}..{end}')
    return sequence[start_index : end_index + 1]
