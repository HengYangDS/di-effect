"""Private pre-push parallel shadow helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

import _hook.runtime.shadow as hook_shadow_module

# ============================================================================
# Private Helpers
# ============================================================================


def _prepare_parallel_shadow_root(
    root: object,
    *,
    host_mode: bool,
    runtime: object,
    shared_env: Optional[dict],
    shared_shadow: bool,
) -> Tuple[Optional[str], int]:
    """Prepare the shared shadow root for one parallel step batch."""
    return hook_shadow_module._prepare_shared_shadow_root(
        hook_label='pre-push',
        root=root,
        host_mode=host_mode,
        shared_shadow=shared_shadow,
        batch_label='parallel batch',
        shared_env=shared_env,
        service=runtime.service,
        prepare_docker_shadow=runtime.prepare_docker_shadow,
    )


def _cleanup_parallel_shadow_root(
    root: object,
    *,
    runtime: object,
    shared_shadow_root: Optional[str],
) -> None:
    """Clean up one shared parallel shadow root."""
    hook_shadow_module._cleanup_shared_shadow_root(
        hook_label='pre-push',
        root=root,
        shadow_root=shared_shadow_root,
        service=runtime.service,
        cleanup_docker_shadow=runtime.cleanup_docker_shadow,
    )
