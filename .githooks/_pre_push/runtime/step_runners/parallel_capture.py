"""Private pre-push parallel capture helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from _hook.repo.surfaces.runtime import load_repo_pythonpath_module

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_captured_output(stdout: str, stderr: str) -> None:
    """Emit captured output in deterministic stdout-then-stderr order."""
    if stdout:
        if not stdout.endswith('\n'):
            stdout = stdout + '\n'
        sys.stdout.write(stdout)
    if stderr:
        if not stderr.endswith('\n'):
            stderr = stderr + '\n'
        sys.stderr.write(stderr)


def _docker_shadow_process_env(root: Path, env: Optional[dict]) -> dict:
    """Return the shadow-process env with canonical repo import paths applied."""
    pythonpath_module = load_repo_pythonpath_module()
    return dict(pythonpath_module.apply_pythonpath(env=env, root=root, bind_current_python=False))


def _run_docker_shadow_with_capture(
    root: Path,
    *,
    command: object,
    service: str,
    sync_back: str,
    env: Optional[dict],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    refresh_shadow_root: bool,
    capture_context: dict,
) -> int:
    """Run one docker-shadow command and emit captured output."""
    code, stdout, stderr = capture_context['run_capture'](
        capture_context['build_docker_shadow_capture_command'](
            command=command,
            service=service,
            sync_back=sync_back,
            env=env,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
        ),
        cwd=root,
        env=_docker_shadow_process_env(root, env),
    )
    _emit_captured_output(stdout, stderr)
    return int(code)


def _parallel_capture_context(runtime: object) -> dict:
    """Return immutable capture dependencies for parallel Docker shadow helpers."""
    return {
        'run_capture': runtime.run_capture,
        'build_docker_shadow_capture_command': runtime.build_docker_shadow_capture_command,
    }


def _serial_capture_runtime(runtime: object, *, capture_context: dict) -> object:
    """Return a runtime variant that captures Docker shadow output serially."""

    def _run_docker_shadow_serial(
        run_root: Path,
        *,
        command: object,
        service: str,
        sync_back: str,
        env: Optional[dict] = None,
        shadow_root: Optional[str] = None,
        reuse_shadow_root: bool = False,
        refresh_shadow_root: bool = False,
    ) -> int:
        return _run_docker_shadow_with_capture(
            run_root,
            command=command,
            service=service,
            sync_back=sync_back,
            env=env,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
            capture_context=capture_context,
        )

    return runtime._replace(run_docker_shadow=_run_docker_shadow_serial)
