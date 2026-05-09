"""Canonical Docker Compose execution helpers.

Responsibility: Provide one shared compose execution helper surface for stack scripts and runtime managers.
Usage: Import from scripts and repo runtime modules instead of re-implementing compose argv building or service probes.
Boundary: Infrastructure-only helpers; callers own domain actions, policy, and report shaping.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_process_result
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_resolved_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.runtime.changed_scope.projection import append_governance_facts_env_args
from di_effect_tooling.repo.runtime.changed_scope.projection import (
    without_governance_facts_control_plane_env,
)
from di_effect_tooling.workflow.collections import normalize_and_dedupe_strings

# ============================================================================
# Types and Constants
# ============================================================================

_SafeRunCommand = Callable[..., Dict[str, object]]
_FindExecutable = Callable[[str], Optional[str]]

# ============================================================================
# Public API
# ============================================================================


def parse_csv_tokens(value: object) -> List[str]:
    """Normalize one comma-separated token set with stable order."""
    raw_items: List[object] = []
    if isinstance(value, str):
        raw_items.extend(value.split(','))
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            raw_items.extend(str(item).split(','))
    elif value is not None:
        raw_items.append(value)
    return normalize_and_dedupe_strings(raw_items)


def build_compose_base_args(
    compose_file: Path,
    profiles: Sequence[str] = (),
    *,
    env_file: Optional[Path] = None,
    project_name: str = '',
) -> List[str]:
    """Build the canonical Docker Compose argv prefix."""
    args = ['docker', 'compose']
    if env_file is not None:
        args.extend(['--env-file', str(env_file)])
    if str(project_name).strip():
        args.extend(['--project-name', str(project_name).strip()])
    args.extend(['-f', str(compose_file)])
    for profile in parse_csv_tokens(list(profiles)):
        args.extend(['--profile', profile])
    return args


def relative_repo_cli_path(root: Path, path: Path) -> str:
    """Return a CLI-safe path preferring repo-relative form under the root."""
    resolved_root = Path(root).resolve()
    resolved_path = Path(path).resolve()
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError:
        return resolved_path.as_posix()


def build_governance_facts_env_args(
    *,
    root: Path,
    output_path: Path,
    base: Optional[str] = None,
    head: Optional[str] = None,
    git_changed_files_fn: Callable[..., Optional[List[str]]] = git_changed_files,
) -> List[str]:
    """Persist one governance-facts manifest and return compose-exec env args."""
    changed_files = _resolve_host_changed_files(
        root,
        base=base,
        head=head,
        git_changed_files_fn=git_changed_files_fn,
    )
    if changed_files is None:
        return []
    governance_manifest_rel_path = _write_governance_facts_manifest(
        root=root,
        output_path=output_path,
        changed_files=changed_files,
    )
    return _build_governance_facts_env_args(
        governance_manifest_rel_path=governance_manifest_rel_path,
    )


def run_safe_command(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run one subprocess safely and normalize the captured output payload."""
    try:
        result = run_command(
            list(command),
            cwd=cwd,
            capture_output=True,
            check=False,
            timeout=float(timeout_seconds),
        )
    except OSError as exc:
        return dict(build_process_result(127, '', str(exc)))
    except ValueError as exc:
        return dict(build_process_result(2, '', str(exc)))
    except subprocess.TimeoutExpired as exc:
        return dict(build_process_result(124, command_stdout(exc), command_stderr(exc)))
    return dict(
        build_process_result(
            command_exit_code(result),
            command_stdout(result),
            command_stderr(result),
        )
    )


def collect_compose_service_status(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    safe_run_command: _SafeRunCommand = run_safe_command,
) -> Dict[str, object]:
    """Collect one normalized compose-service runtime status payload."""
    service_status: Dict[str, object] = {
        'service_name': service_name,
        'container_name': '',
        'container_id': '',
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
    }
    container_id_probe = safe_run_command(
        [
            *build_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
            '-q',
            service_name,
        ],
        timeout_seconds=timeout_seconds,
    )
    if normalize_int(container_id_probe.get('exit_code', 1), default=1) != 0:
        return service_status

    container_ids = [
        line.strip()
        for line in str(container_id_probe.get('stdout') or '').splitlines()
        if line.strip()
    ]
    if not container_ids:
        return service_status

    container_id = container_ids[0]
    service_status['container_id'] = container_id

    name_probe = safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{.Name}}'],
        timeout_seconds=timeout_seconds,
    )
    if normalize_int(name_probe.get('exit_code', 1), default=1) == 0:
        service_status['container_name'] = str(name_probe.get('stdout') or '').strip().lstrip('/')

    inspect = safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{json .State}}'],
        timeout_seconds=timeout_seconds,
    )
    if normalize_int(inspect.get('exit_code', 1), default=1) != 0:
        return service_status

    raw = str(inspect.get('stdout') or '').strip()
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    running = bool(payload.get('Running'))
    health = payload.get('Health') or {}
    health_status = str(health.get('Status') or 'none')
    service_status.update(
        {
            'exists': True,
            'running': running,
            'healthy': running and health_status in {'healthy', 'none'},
            'state_status': str(payload.get('Status') or ('running' if running else 'unknown')),
            'health_status': health_status,
        }
    )
    return service_status


def probe_docker_runtime(
    *,
    timeout_seconds: int,
    safe_run_command: _SafeRunCommand = run_safe_command,
    find_executable_fn: _FindExecutable = find_executable,
) -> Dict[str, object]:
    """Probe Docker daemon and Compose availability."""
    docker_path = find_executable_fn('docker')
    if not docker_path:
        return {
            'available': False,
            'compose_available': False,
            'reason': 'docker_not_found',
            'docker_path': '',
        }
    compose = safe_run_command(['docker', 'compose', 'version'], timeout_seconds=timeout_seconds)
    compose_available = normalize_int(compose.get('exit_code', 1), default=1) == 0
    info = safe_run_command(['docker', 'info'], timeout_seconds=timeout_seconds)
    if normalize_int(info.get('exit_code', 1), default=1) != 0:
        return {
            'available': False,
            'compose_available': compose_available,
            'reason': 'docker_daemon_unreachable',
            'docker_path': docker_path,
            'compose_stderr': compose.get('stderr', ''),
            'info_stderr': info.get('stderr', ''),
        }
    return {
        'available': True,
        'compose_available': compose_available,
        'reason': '' if compose_available else 'docker_compose_unavailable',
        'docker_path': docker_path,
        'compose_version': (str(compose.get('stdout') or '').strip() if compose_available else ''),
        'compose_stderr': str(compose.get('stderr') or ''),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _build_governance_facts_env_args(
    *,
    governance_manifest_rel_path: Optional[str],
) -> List[str]:
    env_args: List[str] = []
    append_governance_facts_env_args(
        env_args,
        governance_facts_manifest=str(governance_manifest_rel_path or '').strip(),
    )
    return env_args


def _resolve_host_changed_files(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
    git_changed_files_fn: Callable[..., Optional[List[str]]],
) -> Optional[List[str]]:
    with without_governance_facts_control_plane_env():
        return git_changed_files_fn(root, base, head)


def _write_governance_facts_manifest(
    *,
    root: Path,
    output_path: Path,
    changed_files: Sequence[str],
) -> Optional[str]:
    _payload, manifest_rel_path = materialize_resolved_governance_facts_and_bind_env(
        {},
        root=root,
        paths=changed_files,
        output_path=output_path,
    )
    return manifest_rel_path
