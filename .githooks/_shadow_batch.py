#!/usr/bin/env python
"""Shared hook shadow lifecycle helpers.

Responsibility: centralize explicit shadow-root prepare/cleanup orchestration for thin hook entrypoints.
Usage: imported by hook execution helpers that batch Docker shadow runs.
Boundary: lifecycle orchestration only; callers decide when shadow reuse is semantically safe.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import sys
import time
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_SHARED_SHADOW_ROOT_PREFIX = (
    Path('/').joinpath('tmp', 'di-effect-shadow', 'repo-hook-shared').as_posix()
)
_PERSISTENT_SHADOW_ROOT_PREFIX = (
    Path('/').joinpath('tmp', 'di-effect-shadow', 'repo-hook-cache').as_posix()
)

# ============================================================================
# Private Helpers
# ============================================================================


def _shared_shadow_root() -> str:
    """Return one explicit shared shadow root path for one reusable hook batch."""
    return '{0}-{1}-{2}'.format(_SHARED_SHADOW_ROOT_PREFIX, os.getpid(), time.time_ns())


def _persistent_shadow_root(repo_root: Path, *, hook_label: str, service: str) -> str:
    """Return one stable per-repo shadow root path for one hook/service pair."""
    repo_token = hashlib.sha256(str(repo_root.resolve()).encode('utf-8')).hexdigest()[:12]
    label_token = (
        ''.join(
            char if char.isalnum() else '-'
            for char in '{0}-{1}'.format(
                str(hook_label).strip().lower(), str(service).strip().lower()
            )
        ).strip('-')
        or 'hook-gate'
    )
    return '{0}/{1}-{2}'.format(_PERSISTENT_SHADOW_ROOT_PREFIX, label_token, repo_token)


def _count_reusable_shadow_segment(
    steps: Sequence[dict],
    start_index: int,
    *,
    can_reuse: Callable[[dict], bool],
) -> int:
    """Count consecutive reusable steps from one start index."""
    count = 0
    for index in range(start_index, len(steps)):
        if not can_reuse(steps[index]):
            break
        count += 1
    return count


def _prepare_shared_shadow_root(  # noqa: PLR0913 - explicit hook shadow lifecycle wiring
    *,
    hook_label: str,
    root: Path,
    host_mode: bool,
    shared_shadow: bool,
    batch_label: str,
    shared_env: Optional[dict],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> Tuple[Optional[str], int]:
    """Prepare one shared shadow root for one reusable docker batch when requested."""
    if host_mode or not shared_shadow:
        return None, 0
    shadow_root = _shared_shadow_root()
    sys.stdout.write(
        '[{0}] preparing shared shadow root for {1}: {2}\n'.format(
            hook_label,
            batch_label,
            shadow_root,
        )
    )
    prepare_code = run_command(
        docker_shadow_admin_command(
            action='prepare',
            python_executable=python_executable,
            module_name=module_name,
            service=service,
            shadow_root=shadow_root,
            env=shared_env,
        ),
        cwd=root,
    )
    if prepare_code != 0:
        sys.stdout.write(
            '[{0}] failed to prepare shared shadow root (exit={1})\n'.format(
                hook_label,
                prepare_code,
            )
        )
        return None, int(prepare_code)
    return shadow_root, 0


def _cleanup_shared_shadow_root(
    *,
    hook_label: str,
    root: Path,
    shadow_root: Optional[str],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> None:
    """Best-effort cleanup for one shared shadow root."""
    if not shadow_root:
        return
    cleanup_code = run_command(
        docker_shadow_admin_command(
            action='cleanup',
            python_executable=python_executable,
            module_name=module_name,
            service=service,
            shadow_root=shadow_root,
            env=None,
        ),
        cwd=root,
    )
    if cleanup_code != 0:
        sys.stderr.write(
            '[{0}] WARN: failed to clean shared shadow root {1} (exit={2}).\n'.format(
                hook_label,
                shadow_root,
                cleanup_code,
            )
        )
