"""Pre-push runtime guard helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Callable
from collections.abc import Iterator
from contextlib import contextmanager
from contextlib import suppress
from functools import partial
from pathlib import Path
from typing import Any

# ============================================================================
# Private Helpers
# ============================================================================


def _build_pre_push_guard(
    *,
    guard_relative: Path,
    open_text: Callable[..., Any],
) -> Callable[..., object]:
    """Return the bound pre-push lock guard context manager."""
    return partial(
        _pre_push_guard,
        guard_relative=guard_relative,
        pid=os.getpid(),
        open_text=open_text,
    )


@contextmanager
def _pre_push_guard(
    root: Path,
    *,
    guard_relative: Path,
    pid: int,
    open_text: Callable[..., Any],
) -> Iterator[None]:
    """Create one lightweight pre-push lock file for concurrent hook avoidance."""
    lock_path = root / guard_relative
    with open_text(lock_path, mode='w', ensure_parent=True) as handle:
        handle.write(f'pid={pid}\n')
    try:
        yield
    finally:
        with suppress(FileNotFoundError):
            lock_path.unlink()
