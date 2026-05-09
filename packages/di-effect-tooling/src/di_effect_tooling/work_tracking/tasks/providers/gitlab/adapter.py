"""GitLab task-adapter entrypoints.

Responsibility: Build GitLab task clients and expose provider operations used by routing code.
Usage: Import from provider-agnostic routing and focused tests.
Boundary: Adapter entrypoints only; HTTP details live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os

from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_PROJECT_ID_ENV
from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_TIMEOUT_DEFAULT
from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_TIMEOUT_ENV
from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_TOKEN_ENV
from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_URL_ENV
from di_effect_tooling.work_tracking.tasks.model import TaskState
from di_effect_tooling.work_tracking.tasks.providers.environment import required_env_value
from di_effect_tooling.work_tracking.tasks.providers.gitlab.client import GitLabTaskClient
from di_effect_tooling.work_tracking.tasks.providers.operations import load_provider_state
from di_effect_tooling.work_tracking.tasks.providers.operations import run_provider_operation
from di_effect_tooling.work_tracking.tasks.providers.payloads import safe_positive_int

# ============================================================================
# Public API
# ============================================================================


def load_gitlab_state() -> TaskState:
    """Load GitLab-backed work-item state."""
    return load_provider_state(provider='gitlab', make_client=make_gitlab_client)


def run_gitlab_task_add(payload: object) -> int:
    """Run GitLab create or upsert operation."""
    return run_provider_operation(
        make_client=make_gitlab_client,
        operation='create_work_item',
        payload=payload,
    )


def run_gitlab_task_update(payload: object) -> int:
    """Run GitLab update operation."""
    return run_provider_operation(
        make_client=make_gitlab_client,
        operation='update_work_item',
        payload=payload,
    )


def run_gitlab_task_move(payload: object) -> int:
    """Run GitLab transition operation."""
    return run_provider_operation(
        make_client=make_gitlab_client,
        operation='transition_work_item',
        payload=payload,
    )


def make_gitlab_client() -> GitLabTaskClient:
    """Build a GitLab task client from environment values."""
    base_url = required_env_value(GITLAB_URL_ENV, provider='gitlab')
    token = required_env_value(GITLAB_TOKEN_ENV, provider='gitlab')
    project_id = required_env_value(GITLAB_PROJECT_ID_ENV, provider='gitlab')
    timeout = safe_positive_int(
        os.environ.get(GITLAB_TIMEOUT_ENV),
        default=GITLAB_TIMEOUT_DEFAULT,
    )
    return GitLabTaskClient(
        base_url=base_url,
        token=token,
        project_id=project_id,
        timeout_seconds=timeout,
    )
