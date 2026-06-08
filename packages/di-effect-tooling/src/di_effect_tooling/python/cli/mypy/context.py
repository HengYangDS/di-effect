"""Private interpreter-selection helpers for the packaged mypy runtime.

Responsibility: resolve interpreter selection, fallback behavior, and run-time env setup.
Usage: called by `di_effect_tooling.python.cli.mypy` while keeping helper ownership internal.
Boundary: helper implementation only; monkeypatch-facing symbols stay on the public runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import cast

from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def resolve_execution_context(
    module: ModuleType,
    target: tuple[int, int],
) -> tuple[tuple[int, int], Path]:
    """Resolve the effective target plus interpreter for one mypy run."""
    python_exe = module._select_python_exe()
    if module.os.environ.get(module.MYPY_ENV_OVERRIDE):
        module._probe_mypy(python_exe)
        return target, python_exe
    python_exe_available = True
    try:
        module._probe_mypy(python_exe)
    except SystemExit:
        python_exe_available = False
    if python_exe_available:
        return target, python_exe
    for candidate in module._iter_candidate_python_paths():
        if candidate == python_exe:
            continue
        try:
            module._probe_mypy(candidate)
        except SystemExit:
            continue
        return target, candidate
    _emit_no_compatible_python_error(module)
    raise SystemExit(1)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_no_compatible_python_error(module: ModuleType) -> None:
    module.emit_line(
        'No compatible python interpreter with mypy found. '
        f'Set {module.MYPY_ENV_OVERRIDE} to a python with mypy installed.',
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


def _python_env_executable(module: ModuleType, env_root: Path, name: str) -> Path:
    return module.python_env_roots.python_env_executable(env_root, name)


def _primary_candidate_env_roots(module: ModuleType) -> tuple[Path, ...]:
    return tuple(
        module.python_env_roots.build_env_roots(
            module.repo_root(),
            env_name=module.MYPY_ENV_ROOTS_ENV,
        )
    )


def _candidate_env_roots(module: ModuleType) -> tuple[Path, ...]:
    return module._primary_candidate_env_roots()


def _yield_env_root_python_paths(
    module: ModuleType,
    env_roots: tuple[Path, ...],
    seen: set[Path],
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


def _candidate_python_paths(module: ModuleType) -> tuple[Path, ...]:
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
    installed_version = module._probe_mypy_version(python_exe)
    if installed_version is None:
        module.emit_line(
            'mypy is not available for the selected interpreter. '
            f'Set {module.MYPY_ENV_OVERRIDE} to a python with mypy installed.',
            file=module.sys.stderr,
        )
        raise SystemExit(1)
    module._warn_if_mypy_version_mismatch(python_exe, installed_version)


def _probe_mypy_version(module: ModuleType, python_exe: Path) -> str | None:
    if module._is_current_python(python_exe):
        if module._current_process_has_module('mypy'):
            return module._current_process_mypy_version()
        return None
    result = module.run_timed_command(
        [
            str(python_exe),
            '-c',
            'import mypy.version; print(mypy.version.__version__)',
        ]
    )
    if not command_ok(result):
        return None
    version = command_stdout(result).strip()
    return version or None


def _current_process_mypy_version(_module: ModuleType) -> str | None:
    try:
        version_module = __import__('mypy.version', fromlist=['__version__'])
    except ImportError:
        return None
    version = getattr(version_module, '__version__', None)
    return str(version).strip() if version else None


def _warn_if_mypy_version_mismatch(
    module: ModuleType,
    python_exe: Path,
    installed_version: str,
) -> None:
    expected_version = module._load_expected_mypy_version(module.repo_root())
    if installed_version == expected_version:
        return
    message = f'ADVISORY: mypy interpreter {python_exe.as_posix()} reports {installed_version}; expected version {expected_version} declared in pyproject.toml. Install or refresh the dev requirements environment or set {module.MYPY_ENV_OVERRIDE}.'
    module.emit_line(
        message,
        file=module.sys.stderr,
    )


def _load_expected_mypy_version(module: ModuleType, root: Path) -> str:
    payload = module.load_toml_mapping(root / module._CONFIG_PATH, encoding='utf-8')
    for requirement in _iter_dev_requirement_strings(payload):
        if _requirement_name(requirement) != 'mypy':
            continue
        version = module._parse_exact_requirement_version(requirement)
        if version:
            return version
        break
    module.emit_line(
        'pyproject.toml dev requirements must include an exact mypy==<version> pin.',
        file=module.sys.stderr,
    )
    raise SystemExit(1)


def _parse_exact_requirement_version(_module: ModuleType, requirement: str) -> str | None:
    base = requirement.split(';', 1)[0].strip()
    if '==' not in base:
        return None
    version = base.split('==', 1)[1].split(',', 1)[0].strip()
    return version or None


def _iter_dev_requirement_strings(payload: object) -> Iterable[str]:
    root = _mapping_or_none(payload)
    if root is None:
        return
    tool = _mapping_or_none(root.get('tool'))
    if tool is None:
        return
    di_effect = _mapping_or_none(tool.get('di_effect'))
    if di_effect is None:
        return
    dev_requirements = _mapping_or_none(di_effect.get('dev_requirements'))
    if dev_requirements is None:
        return
    requirements = _list_or_none(dev_requirements.get('requirements'))
    if requirements is not None:
        yield from _iter_string_items(requirements)
        return
    base = _list_or_none(dev_requirements.get('base'))
    if base is not None:
        yield from _iter_string_items(base)
    markers = _mapping_or_none(dev_requirements.get('markers'))
    if markers is None:
        return
    for marker_requirements in markers.values():
        requirements_list = _list_or_none(marker_requirements)
        if requirements_list is not None:
            yield from _iter_string_items(requirements_list)


def _iter_string_items(items: list[object]) -> Iterable[str]:
    for item in items:
        if isinstance(item, str):
            yield item


def _requirement_name(requirement: str) -> str | None:
    base = requirement.split(';', 1)[0].strip()
    if not base:
        return None
    name = base.split('[', 1)[0].strip()
    for separator in ('==', '>=', '<=', '!=', '~=', '<', '>'):
        if separator in name:
            name = name.split(separator, 1)[0].strip()
            break
    return name.casefold() if name else None


def _mapping_or_none(value: object) -> Mapping[str, object] | None:
    if isinstance(value, dict):
        return cast('Mapping[str, object]', value)
    return None


def _list_or_none(value: object) -> list[object] | None:
    if isinstance(value, list):
        return cast('list[object]', value)
    return None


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
