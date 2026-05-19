"""Resource inspection helpers.

Responsibility: summarize audit artifacts and run resource health check chains.
Usage: import from resource CLI surfaces for read-only inspection workflows.
Boundary: inspection only; pack mutation and catalog sync live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections import Counter
from collections.abc import Callable

from di_effect_stdlib.io.text import open_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.arguments.access import namespace_int
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_RESOURCE_HEALTH_COMMANDS = (
    ('schema', ('resources', 'schema')),
    ('uris', ('resources', 'uris')),
    ('locations', ('resources', 'locations')),
)

# ============================================================================
# Public API
# ============================================================================


def run_resource_audit(args: object) -> int:
    """Execute the resource audit workflow."""
    runtime_args = require_runtime_namespace(args)
    root = repo_root()
    audit_path = resolve_repo_path(
        root,
        namespace_str(runtime_args, 'path', 'var/artifacts/resources/audit.jsonl'),
    )
    if not audit_path.exists():
        emit_line(f'Audit file not found: {audit_path}')
        return 1
    rows = []
    with open_text(audit_path, mode='r') as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    if not rows:
        emit_line('Audit file is empty.')
        return 0

    group_by = namespace_str(runtime_args, 'group_by', 'kind').lower()
    counts = Counter(row.get(group_by, 'unknown') for row in rows)
    emit_line(f'Resource Audit (total={len(rows)}, group_by={group_by}):')
    for value, count in counts.most_common(namespace_int(runtime_args, 'top', 20)):
        emit_line(f'  {value:<40} : {count}')
    return 0


def run_resource_health(_args: object) -> int:
    """Execute the resource health summary workflow."""
    return run_resource_health_checks(python_executable='', emit=emit_line)


def run_resource_health_checks(*, python_executable: str, emit: Callable[[str], None]) -> int:
    """Run resource health check command chain."""
    _ = python_executable
    root = repo_root()
    env = apply_pythonpath(root=root)
    registry_command = build_required_command_plane_tool_command(
        'repo.check.resources.registry',
        '--check',
        python_executable=python_executable,
    )
    commands = (('registry', tuple(registry_command[1:])), *_RESOURCE_HEALTH_COMMANDS)
    for label, command_suffix in commands:
        command = build_repo_local_di_effect_command(root, *command_suffix)
        emit(f'Running {label} check...')
        result = run_command(command, cwd=root, env=env, check=False)
        if not command_ok(result):
            emit(f'FAILED: {label} check')
            return command_exit_code(result)
    emit('Resource health check passed.')
    return 0
