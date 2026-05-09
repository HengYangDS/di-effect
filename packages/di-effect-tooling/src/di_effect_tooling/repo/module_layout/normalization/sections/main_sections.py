"""Module-layout main-section normalization helpers.

Responsibility: Split mixed Main sections into canonical Main and Entrypoint sections when required.
Usage: Import from normalization control helpers.
Boundary: Main and Entrypoint section shaping only; ordering and rendering live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.normalization.sections.partition import strip_blank_edges

# ============================================================================
# Public API
# ============================================================================


def split_main_entrypoint_sections(
    sections: List[Tuple[str, List[str]]],
    context: str,
) -> List[Tuple[str, List[str]]]:
    """Split mixed Main sections into distinct Main and Entrypoint sections when required."""
    if context not in (
        'script',
        'script_shared',
        'tool',
        'example',
        'entrypoint',
        'checker_engine',
        'cli_aggregator',
    ):
        return sections
    if any(name == 'Entrypoint' for name, _content in sections):
        return sections

    normalized: List[Tuple[str, List[str]]] = []
    for name, content in sections:
        if name != 'Main':
            normalized.append((name, content))
            continue
        guard_index = _main_guard_index(content)
        if guard_index is None:
            normalized.append((name, content))
            continue
        main_content = strip_blank_edges(content[:guard_index])
        entrypoint_content = strip_blank_edges(content[guard_index:])
        if main_content:
            normalized.append(('Main', main_content))
        if entrypoint_content:
            normalized.append(('Entrypoint', entrypoint_content))
    return normalized


# ============================================================================
# Private Helpers
# ============================================================================


def _main_guard_index(lines: List[str]) -> Optional[int]:
    for index, line in enumerate(lines):
        if line != line.lstrip():
            continue
        stripped = line.strip()
        if stripped in ("if __name__ == '__main__':", 'if __name__ == "__main__":'):
            return index
    return None
