"""Documentation batch parallel helpers.

Responsibility: Execute markdown-file tasks with docs-specific worker resolution.
Usage: Use in doc scripts that batch independent file checks but need stable result order.
Boundary: No reporting or exception policy; callers own accumulation and error shaping.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import TypeVar

from di_effect_tooling.docs.runtime.paths import resolve_worker_count
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

ResultT = TypeVar('ResultT')

# ============================================================================
# Public API
# ============================================================================


def map_doc_files(
    md_files: Sequence[Path],
    *,
    runner: Callable[[Path], ResultT],
    jobs: int,
    default_max_jobs: int,
    serial_runner: Optional[Callable[[Path], ResultT]] = None,
) -> List[ResultT]:
    """Return markdown-file task results in input order."""
    if not md_files:
        return []
    worker_count = resolve_worker_count(jobs, len(md_files), default_max=default_max_jobs)
    active_runner = runner if worker_count > 1 or serial_runner is None else serial_runner
    return map_ordered_tasks(md_files, runner=active_runner, workers=worker_count)
