"""Private cache helpers for the packaged mypy runtime.

Responsibility: host cache eligibility, fingerprinting, and scoped cache orchestration.
Usage: called by `di_effect_tooling.python.cli.mypy` to keep the public runtime surface small.
Boundary: mypy-specific cache context only; generic scoped cache lifecycle stays in workflow.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

from . import execution as mypy_execution

# ============================================================================
# Public API
# ============================================================================


def current_mypy_module_path(module: ModuleType, python_exe: Path) -> Optional[Path]:
    """Return the resolved mypy module file for one interpreter."""
    if module._is_current_python(python_exe):
        spec = importlib.util.find_spec('mypy')
        origin = None if spec is None else spec.origin
    else:
        try:
            result = module.run_timed_command(
                [
                    str(python_exe),
                    '-c',
                    (
                        'import importlib.util, pathlib, sys; '
                        "spec = importlib.util.find_spec('mypy'); "
                        'origin = None if spec is None else spec.origin; '
                        "sys.stdout.write('' if not origin else "
                        'str(pathlib.Path(origin).resolve()))'
                    ),
                ]
            )
        except OSError:
            return None
        if not command_ok(result):
            return None
        origin = command_stdout(result).strip()
    if not origin:
        return None
    path = Path(origin)
    return path if path.exists() else None


def compute_fingerprint(
    module: ModuleType,
    root: Path,
    targets: List[str],
    *,
    python_exe: Path,
    python_version: Tuple[int, int],
    env: Dict[str, str],
) -> Optional[str]:
    """Return the cache fingerprint for one mypy target batch."""
    module_file = module._current_mypy_module_path(python_exe)
    if module_file is None:
        return None
    module_path = getattr(module, '__file__', None)
    if module_path is None:
        return None
    try:
        python_path = python_exe.resolve().as_posix()
    except OSError:
        return None
    return module.compute_file_fingerprint(
        root,
        targets,
        static_paths=[
            root / module._CONFIG_PATH,
            Path(module_path),
            Path(__file__),
            Path(mypy_execution.__file__),
            module_file,
        ],
        extra_tokens=[
            f'python:{python_path}',
            f'python_version:{python_version[0]}.{python_version[1]}',
            'pythonpath:{}'.format(str(env.get('PYTHONPATH', ''))),
            'mypypath:{}'.format(str(env.get('MYPYPATH', ''))),
        ],
    )


def run_with_cache_if_possible(
    module: ModuleType,
    root: Path,
    env: Dict[str, str],
    python_exe: Path,
    targets: List[str],
    *,
    use_daemon: bool,
    requested_target: Tuple[int, int],
    effective_target: Tuple[int, int],
    allow_typed_ast_fallback: bool,
) -> Optional[int]:
    """Run mypy through the scoped cache path when the context is cache-safe."""

    def fingerprint_for_targets(items: Sequence[str]) -> Optional[str]:
        return module._compute_fingerprint(
            root,
            list(items),
            python_exe=python_exe,
            python_version=effective_target,
            env=env,
        )

    return module.run_scoped_batch_cache_if_possible(
        root=root,
        targets=targets,
        spec=module._SCOPED_CACHE,
        batch_builder=lambda items: module._mypy_target_batches(list(items), use_daemon=use_daemon),
        fingerprint_for_targets=fingerprint_for_targets,
        run_batches=lambda missing_batches: module._run_mypy_batches(
            root,
            env,
            python_exe,
            missing_batches,
            use_daemon=use_daemon,
            python_version=effective_target,
        ),
        emit_cache_hit=lambda: module.emit_check_skip('Mypy', reason='cache hit'),
        can_cache_context=lambda: module._can_cache_context(
            python_exe,
            requested_target,
            effective_target,
            allow_typed_ast_fallback=allow_typed_ast_fallback,
        ),
    )
