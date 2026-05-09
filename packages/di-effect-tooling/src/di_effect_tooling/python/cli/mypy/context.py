"""Private interpreter-selection helpers for the packaged mypy runtime.

Responsibility: resolve interpreter selection, fallback behavior, and run-time env setup.
Usage: called by `di_effect_tooling.python.cli.mypy` while keeping helper ownership internal.
Boundary: helper implementation only; monkeypatch-facing symbols stay on the public runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import ModuleType
from typing import Iterable
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_output

# ============================================================================
# Public API
# ============================================================================


def resolve_execution_context(
    module: ModuleType,
    target: Tuple[int, int],
    *,
    allow_typed_ast_fallback: bool,
) -> Tuple[Tuple[int, int], Path]:
    """Resolve the effective target plus interpreter for one mypy run."""
    python_exe = module._select_python_exe()
    if module.os.environ.get(module.MYPY_ENV_OVERRIDE):
        effective_target = _resolve_override_target(
            module,
            target,
            python_exe,
            allow_typed_ast_fallback=allow_typed_ast_fallback,
        )
        return effective_target, python_exe
    return _resolve_discovered_context(
        module,
        target,
        python_exe,
        allow_typed_ast_fallback=allow_typed_ast_fallback,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_override_target(
    module: ModuleType,
    target: Tuple[int, int],
    python_exe: Path,
    *,
    allow_typed_ast_fallback: bool,
) -> Tuple[int, int]:
    module._probe_mypy(python_exe)
    if not module._requires_typed_ast(target) or module._has_typed_ast(python_exe):
        return target
    return _resolve_typed_ast_fallback_target(
        module,
        target,
        python_exe,
        allow_typed_ast_fallback=allow_typed_ast_fallback,
    )


def _resolve_discovered_context(
    module: ModuleType,
    target: Tuple[int, int],
    python_exe: Path,
    *,
    allow_typed_ast_fallback: bool,
) -> Tuple[Tuple[int, int], Path]:
    compatibility = _probe_candidate_python(module, python_exe, target)
    if compatibility is True:
        return target, python_exe
    fallback_python = python_exe if compatibility is False else None
    for candidate in module._iter_candidate_python_paths():
        if candidate == python_exe:
            continue
        compatibility = _probe_candidate_python(module, candidate, target)
        if compatibility is True:
            return target, candidate
        if compatibility is False and fallback_python is None:
            fallback_python = candidate
    return _resolve_discovered_fallback(
        module,
        target,
        fallback_python,
        allow_typed_ast_fallback=allow_typed_ast_fallback,
    )


def _probe_candidate_python(
    module: ModuleType,
    python_exe: Path,
    target: Tuple[int, int],
) -> Optional[bool]:
    try:
        module._probe_mypy(python_exe)
    except SystemExit:
        return None
    return not (module._requires_typed_ast(target) and not module._has_typed_ast(python_exe))


def _resolve_discovered_fallback(
    module: ModuleType,
    target: Tuple[int, int],
    fallback_python: Optional[Path],
    *,
    allow_typed_ast_fallback: bool,
) -> Tuple[Tuple[int, int], Path]:
    if (
        module._requires_typed_ast(target)
        and allow_typed_ast_fallback
        and fallback_python is not None
    ):
        effective_target = module._typed_ast_fallback_target(target)
        _emit_typed_ast_fallback(module, target, effective_target, fallback_python)
        return effective_target, fallback_python
    _emit_no_compatible_python_error(module)
    raise SystemExit(1)


def _resolve_typed_ast_fallback_target(
    module: ModuleType,
    target: Tuple[int, int],
    python_exe: Path,
    *,
    allow_typed_ast_fallback: bool,
) -> Tuple[int, int]:
    if not allow_typed_ast_fallback:
        _emit_missing_typed_ast_error(module, target)
        raise SystemExit(1)
    effective_target = module._typed_ast_fallback_target(target)
    _emit_typed_ast_fallback(module, target, effective_target, python_exe)
    return effective_target


def _emit_missing_typed_ast_error(module: ModuleType, target: Tuple[int, int]) -> None:
    module.emit_line(
        f'typed_ast is required for python_version {target[0]}.{target[1]}. '
        f'Install typed-ast or set {module.MYPY_ENV_OVERRIDE} to a python with typed-ast installed.',
        file=module.sys.stderr,
    )


def _emit_no_compatible_python_error(module: ModuleType) -> None:
    module.emit_line(
        'No compatible python interpreter with mypy found. '
        f'Set {module.MYPY_ENV_OVERRIDE} to a python with mypy and typed-ast installed.',
        file=module.sys.stderr,
    )


def _emit_typed_ast_fallback(
    module: ModuleType,
    requested: Tuple[int, int],
    effective: Tuple[int, int],
    python_exe: Path,
) -> None:
    if not module.get_env_bool(module.MYPY_TYPED_AST_FALLBACK_NOTICE_ENV, default=False):
        return
    module.emit_line(
        f'typed_ast unavailable for {python_exe}; fallback mypy target {effective[0]}.{effective[1]} (requested {requested[0]}.{requested[1]}). '
        f'Set {module.MYPY_TYPED_AST_FALLBACK_ENV}=0 to fail hard.',
        file=module.sys.stderr,
    )


def _build_run_env(module: ModuleType) -> dict:
    env = module.apply_pythonpath()
    module._add_warning_filter(env, 'ignore::DeprecationWarning')
    module._ensure_mypy_path(env)
    return env


def _is_current_python(module: ModuleType, python_exe: Path) -> bool:
    current = Path(module.sys.executable)
    try:
        return python_exe.resolve() == current.resolve()
    except OSError:
        return python_exe == current


def _current_process_has_module(module: ModuleType, name: str) -> bool:
    return module.importlib.util.find_spec(name) is not None


def _has_typed_ast(module: ModuleType, python_exe: Path) -> bool:
    if module._is_current_python(python_exe):
        return module._current_process_has_module('typed_ast')
    result = module.run_timed_command([str(python_exe), '-c', 'import typed_ast'])
    return command_ok(result)


def _python_env_executable(module: ModuleType, env_root: Path, name: str) -> Path:
    return module.python_env_roots.python_env_executable(env_root, name)


def _primary_candidate_env_roots(module: ModuleType) -> Tuple[Path, ...]:
    return tuple(
        module.python_env_roots.build_env_roots(
            module.repo_root(),
            env_name=module.MYPY_ENV_ROOTS_ENV,
        )
    )


def _candidate_env_roots(module: ModuleType) -> Tuple[Path, ...]:
    return module._primary_candidate_env_roots()


def _yield_env_root_python_paths(
    module: ModuleType,
    env_roots: Tuple[Path, ...],
    seen: Set[Path],
) -> Iterable[Path]:
    for env_root in env_roots:
        if not env_root.exists():
            continue
        for name in module._PREFERRED_ENV_NAMES:
            candidate = module._python_env_executable(env_root, name)
            if not candidate.exists() or candidate in seen:
                continue
            seen.add(candidate)
            yield candidate


def _iter_candidate_python_paths(module: ModuleType) -> Iterable[Path]:
    current = Path(module.sys.executable)
    seen = {current}
    yield current
    yield from _yield_env_root_python_paths(module, module._primary_candidate_env_roots(), seen)


def _candidate_python_paths(module: ModuleType) -> Tuple[Path, ...]:
    return tuple(module._iter_candidate_python_paths())


def _select_python_exe(module: ModuleType) -> Path:
    override = module.os.environ.get(module.MYPY_ENV_OVERRIDE)
    if override:
        if module.os.path.isabs(override) or module.os.path.sep in override:
            path = Path(override).expanduser()
            if not path.exists():
                module.emit_line(
                    f'{module.MYPY_ENV_OVERRIDE}={override} does not exist',
                    file=module.sys.stderr,
                )
                raise SystemExit(1)
            return path
        resolved = module.find_executable(override)
        if resolved:
            return Path(resolved)
        module.emit_line(
            f'{module.MYPY_ENV_OVERRIDE}={override} does not exist and is not on PATH',
            file=module.sys.stderr,
        )
        raise SystemExit(1)
    return Path(module.sys.executable)


def _probe_mypy(module: ModuleType, python_exe: Path) -> None:
    if module._is_current_python(python_exe):
        if module._current_process_has_module('mypy'):
            return
        module.emit_line(
            'mypy is not available for the selected interpreter. '
            f'Set {module.MYPY_ENV_OVERRIDE} to a python with mypy installed.',
            file=module.sys.stderr,
        )
        raise SystemExit(1)
    result = module.run_timed_command([str(python_exe), '-m', 'mypy', '--version'])
    if not command_ok(result):
        combined = command_output(result, separator='')
        if 'typed_ast' in combined:
            return
        module.emit_line(
            'mypy is not available for the selected interpreter. '
            f'Set {module.MYPY_ENV_OVERRIDE} to a python with mypy installed.',
            file=module.sys.stderr,
        )
        raise SystemExit(1)


def _add_warning_filter(_module: ModuleType, env: dict, filter_spec: str) -> None:
    current = env.get('PYTHONWARNINGS', '')
    if not current:
        env['PYTHONWARNINGS'] = filter_spec
        return
    parts = [item.strip() for item in current.split(',') if item.strip()]
    if filter_spec in parts:
        return
    env['PYTHONWARNINGS'] = ','.join([filter_spec, *parts])


def _ensure_mypy_path(_module: ModuleType, env: dict) -> None:
    if env.get('MYPYPATH'):
        return
    pythonpath = env.get('PYTHONPATH')
    if pythonpath:
        env['MYPYPATH'] = pythonpath
