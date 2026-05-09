"""Private pre-push runtime state helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence

# ============================================================================
# Private Helpers
# ============================================================================


class _RunState:
    """Mutable state shared across pre-push orchestration helpers."""

    def __init__(
        self,
        *,
        root: Path,
        started_total: float,
        host_mode: bool,
        force_docker_mode: bool,
        strict_mode: bool,
        run_hardening: bool,
    ) -> None:
        self.root = root
        self.started_total = started_total
        self.host_mode = host_mode
        self.force_docker_mode = force_docker_mode
        self.strict_mode = strict_mode
        self.run_hardening = run_hardening
        self.changed_files: Optional[Sequence[str]] = None
        self.template_checks_required: bool = True
        self.full_policy_required: bool = False
        self.governance_manifest_rel_path: Optional[str] = None
        self.stage_seconds: Dict[str, float] = {
            'docker_gate': 0.0,
            'serial_steps': 0.0,
            'template_steps': 0.0,
            'total': 0.0,
        }


def _build_state(
    *,
    runtime: object,
    started_total: float,
    strict_mode: bool,
    run_hardening: bool,
) -> _RunState:
    """Build shared run state from top-level hook inputs."""
    return _RunState(
        root=runtime.repo_root(),
        started_total=started_total,
        host_mode=bool(runtime.allow_host_gates()),
        force_docker_mode=bool(runtime.force_docker_gates()),
        strict_mode=strict_mode,
        run_hardening=run_hardening,
    )


def _finish(*, runtime: object, state: _RunState, exit_code: int) -> int:
    """Finalize telemetry and return the persisted exit code."""
    state.stage_seconds['total'] = max(0.0, runtime.monotonic() - state.started_total)
    return int(
        runtime.finalize_pre_push(
            root=state.root,
            host_mode=state.host_mode,
            governance_manifest_rel_path=state.governance_manifest_rel_path,
            stage_seconds=state.stage_seconds,
            exit_code=int(exit_code),
            state=state,
        )
    )
