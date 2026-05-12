"""Shared smoke helpers for canonical CLI entrypoint contract tests."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from typing import Dict
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from tests._factories import repository_root

# ============================================================================
# Public API
# ============================================================================


def run_capture(args: Sequence[str]) -> subprocess.CompletedProcess:
    """Run one subprocess command in the repository root."""
    return run_command(
        list(args),
        check=False,
        cwd=repository_root(),
        env=_entrypoint_env(),
        capture_output=True,
        text=True,
        timeout=30,
    )


def assert_help_path(rel_path: str) -> None:
    """Assert that one direct path entrypoint serves help successfully."""
    _assert_help(
        [sys.executable, rel_path, '--help'], target=rel_path, kind='direct path entrypoint'
    )


def assert_help_module(module_name: str) -> None:
    """Assert that one module entrypoint serves help successfully."""
    _assert_help(
        [sys.executable, '-m', module_name, '--help'],
        target=module_name,
        kind='module entrypoint',
    )


def assert_import_path(rel_path: str) -> None:
    """Assert that one direct path entrypoint imports without bootstrap errors."""
    completed = run_capture(
        [
            sys.executable,
            '-c',
            (
                f"import runpy; runpy.run_path({rel_path!r}, run_name='direct_entrypoint_import_contract')"
            ),
        ]
    )
    _assert_success(completed, target=rel_path, kind='direct script import')


def assert_import_module(module_name: str) -> None:
    """Assert that one module entrypoint imports without bootstrap errors."""
    completed = run_capture(
        [
            sys.executable,
            '-c',
            (
                'import runpy; '
                f"runpy.run_module({module_name!r}, run_name='module_entrypoint_import_contract')"
            ),
        ]
    )
    _assert_success(completed, target=module_name, kind='module import')


def discover_run_app_entrypoints(relative_root: str) -> Tuple[Tuple[str, str], ...]:
    """Return direct/module pairs for docs entrypoints that use ``run_app``."""
    root = repository_root() / relative_root
    pairs = []
    for path in sorted(root.rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        if 'run_app(' not in text or "if __name__ == '__main__':" not in text:
            continue
        rel_path = path.relative_to(repository_root()).as_posix()
        pairs.append((rel_path, rel_path[:-3].replace('/', '.')))
    return tuple(pairs)


# ============================================================================
# Private Helpers
# ============================================================================


def _entrypoint_env() -> Dict[str, str]:
    """Return a subprocess env with repo package sources activated."""
    return apply_pythonpath(root=repository_root())


def _assert_help(args: Sequence[str], *, target: str, kind: str) -> None:
    completed = run_capture(args)
    _assert_success(completed, target=target, kind=kind)
    assert 'Usage' in completed.stdout


def _assert_success(
    completed: subprocess.CompletedProcess,
    *,
    target: str,
    kind: str,
) -> None:
    assert completed.returncode == 0, (
        f'{kind} failed for {target}:\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}'
    )
