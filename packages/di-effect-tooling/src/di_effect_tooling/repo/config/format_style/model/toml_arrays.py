"""TOML array helpers for config format-style checks.

Responsibility: detect inline-array policy violations in tracked TOML config files.
Usage: import inline-array checks from the format-style runtime and focused tests.
Boundary: read tracked lint TOML files only; no mutation or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import parse_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.lint.paths.roots import LINT_DIR
from di_effect_tooling.repo.config.format_style.engines.loading import int_value

from .constants import MULTILINE_ARRAY_MIN_ITEMS_FLOOR

# ============================================================================
# Public API
# ============================================================================


def check_lint_toml_inline_arrays(issues: list, root: Path, style_toml: dict) -> None:
    """Require multi-item inline arrays to use multiline form in lint TOML configs."""
    min_items = int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None or min_items < MULTILINE_ARRAY_MIN_ITEMS_FLOOR:
        return

    lint_root = root / LINT_DIR
    if not lint_root.exists():
        return

    for path in sorted(lint_root.rglob('*.toml')):
        rel = path.relative_to(root)
        for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
            if line_has_multi_item_inline_array(line, min_items):
                issues.append(
                    f'{rel.as_posix()}:{line_no} inline arrays with >= {min_items} '
                    'items must be multiline'
                )


def line_has_multi_item_inline_array(line: str, min_items: int) -> bool:
    """Return whether a TOML assignment line has an inline array of at least ``min_items``."""
    if min_items < 1 or '=' not in line or '[' not in line or ']' not in line:
        return False
    try:
        payload = parse_toml_mapping(line)
    except (TypeError, ValueError):
        return False
    if len(payload) != 1:
        return False
    value = next(iter(payload.values()))
    return isinstance(value, list) and len(value) >= min_items
