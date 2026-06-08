"""Tests for policy execution progress evidence."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

import di_effect_tooling.repo.policy.model.step_identity.repo.layout as layout_step_ids
import di_effect_tooling.repo.policy.runtime.execution.progress as module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

if TYPE_CHECKING:
    from di_effect_tooling.evidence.session import EvidenceSession

# ============================================================================
# Tests
# ============================================================================


def test_policy_step_progress_emits_sequential_heartbeat() -> None:
    lines: list[str] = []

    class Evidence:
        def emit(self, message: str) -> None:
            lines.append(message)

    module.emit_policy_step_progress(
        {'label': 'Repo quality inventory check'},
        args=RuntimeNamespace(policy_mode='full'),
        evidence=cast('EvidenceSession', Evidence()),
        step_index=3,
        step_count=9,
        resource_class='standard',
    )

    assert lines == [
        'Policy progress: running Repo quality inventory check (3/9); mode=full, resource=standard.'
    ]


def test_policy_step_progress_is_limited_to_preflight_cache_steps() -> None:
    assert module.policy_step_progress_enabled({'step_id': layout_step_ids.STEP_ID_MODULE_LAYOUT})
    assert not module.policy_step_progress_enabled({'label': 'No cache policy'})
