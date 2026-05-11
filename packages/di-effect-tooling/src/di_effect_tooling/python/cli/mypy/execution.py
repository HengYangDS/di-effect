"""Private execution helpers for the packaged mypy runtime.

Responsibility: host batched mypy and dmypy execution to keep the public runtime module smaller.
Usage: called by `di_effect_tooling.python.cli.mypy`.
Boundary: helper implementation only; monkeypatch-facing symbols stay on the public runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import ModuleType
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_output
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def run_mypy_targets(
    module: ModuleType,
    root: Path,
    env: Dict[str, str],
    python_exe: Path,
    targets: List[str],
    *,
    use_daemon: bool,
    python_version: Tuple[int, int],
) -> int:
    """Run mypy for the requested targets using computed batches."""
    batches = module._mypy_target_batches(targets, use_daemon=use_daemon)
    return module._run_mypy_batches(
        root,
        env,
        python_exe,
        batches,
        use_daemon=use_daemon,
        python_version=python_version,
    )


def run_mypy_batches(
    module: ModuleType,
    root: Path,
    env: Dict[str, str],
    python_exe: Path,
    batches: List[List[str]],
    *,
    use_daemon: bool,
    python_version: Tuple[int, int],
) -> int:
    """Run mypy for each target batch and return the first failure code."""
    exit_code = 0
    for batch in batches:
        code = module._run_mypy(
            root,
            env,
            python_exe,
            batch,
            use_daemon=use_daemon,
            python_version=python_version,
        )
        if code != 0 and exit_code == 0:
            exit_code = code
    return exit_code


def run_mypy(
    module: ModuleType,
    root: Path,
    env: Dict[str, str],
    python_exe: Path,
    targets: List[str],
    *,
    use_daemon: bool,
    python_version: Tuple[int, int],
) -> int:
    """Run mypy once for one computed batch of targets."""
    python_exe_arg = python_exe.as_posix()
    if use_daemon:
        if not targets:
            module.emit_line(
                'dmypy requested without targets; falling back to full mypy.',
                file=module.sys.stderr,
            )
        elif module._probe_dmypy(python_exe):
            code, fallback = module._run_dmypy(root, env, python_exe, targets, python_version)
            if not fallback:
                return code
            module.emit_line('dmypy failed; falling back to mypy.', file=module.sys.stderr)
        else:
            module.emit_line('dmypy not available; falling back to mypy.', file=module.sys.stderr)
    command = [
        python_exe_arg,
        '-m',
        'mypy',
        '--no-incremental',
        '--python-version',
        f'{python_version[0]}.{python_version[1]}',
        *(['--no-warn-unused-configs'] if targets else []),
        *targets,
    ]
    result = module.run_command(command, cwd=root, env=env)
    return command_exit_code(result)


def probe_dmypy(module: ModuleType, python_exe: Path) -> bool:
    """Return whether dmypy is available for one interpreter."""
    if module._is_current_python(python_exe):
        return module._current_process_has_module('mypy.dmypy')
    result = module.run_timed_command(
        [str(python_exe), '-m', 'mypy.dmypy', '--version'],
    )
    return command_ok(result)


def run_dmypy(
    module: ModuleType,
    root: Path,
    env: Dict[str, str],
    python_exe: Path,
    targets: List[str],
    python_version: Tuple[int, int],
) -> Tuple[int, bool]:
    """Run dmypy and report whether the caller should fall back to plain mypy."""
    cache_root = root / 'var' / 'cache' / 'mypy'
    cache_root.mkdir(parents=True, exist_ok=True)
    status_file = cache_root / 'dmypy.json'
    command = [
        str(python_exe),
        '-m',
        'mypy.dmypy',
        '--status-file',
        str(status_file),
        'run',
        '--',
        '--python-version',
        f'{python_version[0]}.{python_version[1]}',
        *targets,
    ]
    result = module.run_timed_command(command, cwd=root, env=env)
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    combined = command_output(result, separator='')
    if command_ok(result):
        if combined:
            module.sys.stdout.write(combined)
        return 0, False
    if command_exit_code(result) == module._DMYPY_FALLBACK_CODE:
        if combined:
            module.emit_line(combined.strip(), file=module.sys.stderr)
        return command_exit_code(result), True
    if stdout:
        module.sys.stdout.write(stdout)
    if stderr:
        module.sys.stderr.write(stderr)
    return command_exit_code(result), False
