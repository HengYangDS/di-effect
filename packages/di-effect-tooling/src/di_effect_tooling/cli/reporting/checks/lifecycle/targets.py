"""Shared check CLI target-file expansion helpers.

Responsibility: expand scoped target-file options for check command lifecycle helpers.
Usage: import from check lifecycle helpers that accept ``--targets-file`` inputs.
Boundary: target expansion only; command parsing and reporting stay with lifecycle owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings

# ============================================================================
# Types and Constants
# ============================================================================

TARGETS_FILE_OPTION = '--targets-file'
TARGETS_FILE_APPEND_OPTIONS = {TARGETS_FILE_OPTION: 'targets_files'}

# ============================================================================
# Public API
# ============================================================================


def expand_targets_file_args(tokens: Sequence[str]) -> Tuple[Tuple[str, ...], Optional[str]]:
    """Expand shared ``--targets-file`` tokens into positional target arguments."""
    expanded = []
    target_files = []
    index = 0
    while index < len(tokens):
        token = str(tokens[index])
        if token == TARGETS_FILE_OPTION:
            if index + 1 >= len(tokens):
                return tuple(expanded), f'missing value for option: {TARGETS_FILE_OPTION}'
            target_files.append(Path(str(tokens[index + 1])))
            index += 2
            continue
        expanded.append(token)
        index += 1
    merged = tuple(expanded)
    for target_file in target_files:
        merged = tuple(merge_scoped_target_strings(merged, targets_file=target_file))
    return merged, None
