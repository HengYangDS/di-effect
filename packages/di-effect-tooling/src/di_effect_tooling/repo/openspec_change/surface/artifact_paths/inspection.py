"""OpenSpec artifact-path inspection helpers.

Responsibility: scan governed text for noncanonical artifact-path residue.
Usage: imported by package facade and script-owned contract checks.
Boundary: text inspection only; governed-path discovery and cache fingerprinting stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.text import read_lines

from .archive import collect_noncanonical_archive_structure_issues

# ============================================================================
# Types and Constants
# ============================================================================

_NONCANONICAL_PATH_PATTERNS = (
    (
        'artifacts/spec_toolchain_probe.live.json',
        re.compile(r'artifacts/spec_toolchain_probe\.live\.json'),
    ),
    (
        'var/artifacts/specs/spec_toolchain_probe',
        re.compile(r'var/artifacts/specs/spec_toolchain_probe'),
    ),
    (
        'openspec/changes/active/',
        re.compile(r'openspec/changes/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/specs/active/',
        re.compile(r'openspec/specs/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/specs/archive/',
        re.compile(r'openspec/specs/archive(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/decisions/active/',
        re.compile(r'openspec/decisions/active(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/decisions/archive/',
        re.compile(r'openspec/decisions/archive(?=/|`|\s|[),.;:!?]|$)'),
    ),
    (
        'openspec/changes/archive/YYYY-MM/',
        re.compile(r'openspec/changes/archive/\d{4}-\d{2}(?=/|`|\s|[),.;:!?]|$)'),
    ),
)

# ============================================================================
# Public API
# ============================================================================


def collect_issues(root: Path, paths: Iterable[Path]) -> List[str]:
    """Return noncanonical OpenSpec artifact-path issues from governed text files."""
    issues: List[str] = []
    for path in paths:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(lines, 1):
            for marker, pattern in _NONCANONICAL_PATH_PATTERNS:
                if pattern.search(line) is None:
                    continue
                issues.append(f"{rel}:{idx} contains noncanonical marker '{marker}'")
    issues.extend(collect_noncanonical_archive_structure_issues(root))
    return issues
