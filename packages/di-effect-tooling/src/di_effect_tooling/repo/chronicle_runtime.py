"""Chronicle runtime helpers.

Responsibility: Resolve Chronicle-first inputs and project normalized
Chronicle rows for repo-local workflows.
Usage: Call from repo-local workflows before reading Chronicle-backed JSONL
streams or when emitting governed Chronicle envelopes.
Boundary: Repo-local path resolution and Chronicle row projection only; no
scoring or policy decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.event_rows import event_status
from di_effect_contracts.repo.event_rows import event_task_id
from di_effect_contracts.repo.event_rows import event_timestamp
from di_effect_contracts.repo.event_rows import event_type
<<<<<<< HEAD
||||||| cdf0a5b61
=======

>>>>>>> dev
from di_effect_tooling.repo._chronicle_runtime_loading import load_chronicle_rows
from di_effect_tooling.repo._chronicle_runtime_loading import load_kernel_chronicle_rows
from di_effect_tooling.repo._chronicle_runtime_loading import load_runtime_chronicle_rows
from di_effect_tooling.repo._chronicle_runtime_loading import load_transition_chronicle_rows
from di_effect_tooling.repo._chronicle_runtime_normalization import (
    normalize_transition_chronicle_event,
)
from di_effect_tooling.repo._chronicle_runtime_projection import project_execution_chronicle_event
from di_effect_tooling.repo._chronicle_runtime_projection import project_plan_chronicle_event
from di_effect_tooling.repo._chronicle_runtime_projection import project_proof_chronicle_event
from di_effect_tooling.repo._chronicle_runtime_projection import project_run_chronicle_event
from di_effect_tooling.repo._chronicle_runtime_projection import project_transition_chronicle_event
from di_effect_tooling.repo._chronicle_runtime_resolution import resolve_chronicle_input
from di_effect_tooling.repo._chronicle_runtime_resolution import resolve_chronicle_rows
from di_effect_tooling.repo._chronicle_runtime_resolution import resolve_primary_worktree_root
from di_effect_tooling.repo._chronicle_runtime_resolution import resolve_runtime_fact_rows
from di_effect_tooling.repo._chronicle_runtime_resolution import resolve_shared_chronicle_file
from di_effect_tooling.repo._chronicle_runtime_resolution import (
    serialize_chronicle_input_resolution,
)
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_FAILURE_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_JSONL_REL
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_PATH_DEFAULT
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_SUCCESS_ESCAPE_DISTANCE
from di_effect_tooling.repo._chronicle_runtime_shared import CHRONICLE_TAO_REF

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CHRONICLE_FAILURE_ESCAPE_DISTANCE',
    'CHRONICLE_JSONL_REL',
    'CHRONICLE_PATH_DEFAULT',
    'CHRONICLE_SUCCESS_ESCAPE_DISTANCE',
    'CHRONICLE_TAO_REF',
    'event_status',
    'event_task_id',
    'event_timestamp',
    'event_type',
    'load_chronicle_rows',
    'load_kernel_chronicle_rows',
    'load_runtime_chronicle_rows',
    'load_transition_chronicle_rows',
    'normalize_transition_chronicle_event',
    'project_execution_chronicle_event',
    'project_plan_chronicle_event',
    'project_proof_chronicle_event',
    'project_run_chronicle_event',
    'project_transition_chronicle_event',
    'resolve_chronicle_input',
    'resolve_chronicle_rows',
    'resolve_runtime_fact_rows',
    'resolve_shared_chronicle_file',
    'resolve_primary_worktree_root',
    'serialize_chronicle_input_resolution',
]
