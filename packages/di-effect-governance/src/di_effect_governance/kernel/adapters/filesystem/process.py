"""Filesystem governance process execution owner.

Responsibility: run explicit filesystem-adapter commands behind one process lifecycle boundary.
Usage: import ``run_filesystem_process_command(...)`` from filesystem governance adapters.
Boundary: local subprocess execution and command-result normalization only; no proof selection,
evidence writing, transition planning, or governance mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Mapping
from typing import Union

from .io import truncate

# ============================================================================
# Types and Constants
# ============================================================================

PathRef = Union[str, Path]

# ============================================================================
# Public API
# ============================================================================


def run_filesystem_process_command(
    root: PathRef,
    command: str,
    *,
    schema_version: str,
    timeout_seconds: int,
    capture_chars: int,
) -> Mapping[str, object]:
    """Run one shell command and return a serializable result payload."""
    try:
        completed = subprocess.run(  # noqa: S602
            command,
            cwd=str(root),
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=timeout_seconds or None,
            check=False,
        )
        return {
            'schema_version': schema_version,
            'command': command,
            'returncode': completed.returncode,
            'stdout': truncate(completed.stdout, capture_chars),
            'stderr': truncate(completed.stderr, capture_chars),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            'schema_version': schema_version,
            'command': command,
            'returncode': 124,
            'stdout': truncate(exc.stdout, capture_chars),
            'stderr': truncate(exc.stderr, capture_chars),
            'timed_out': True,
        }
