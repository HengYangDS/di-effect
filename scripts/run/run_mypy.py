"""Run mypy with SSOT Python target."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.target_batches import batch_python_targets_by_package

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


MYPY_ENV_OVERRIDE = 'DI_EFFECT_MYPY_PYTHON'
MYPY_CONDA_ENVS_ENV = 'DI_EFFECT_MYPY_CONDA_ENVS'
MYPY_ENV_ROOT = '.conda/envs'
MYPY_TYPED_AST_FALLBACK_ENV = 'DI_EFFECT_MYPY_ALLOW_TYPED_AST_FALLBACK'
MYPY_HOME_ENV_ROOTS = ('miniconda3/envs', 'anaconda3/envs', 'miniforge3/envs', 'mambaforge/envs')
PREFERRED_ENV_NAMES = (
    'py312',
    'py311',
    'py310',
    'py39',
    'py38',
    'py37',
    'py36',
    'py313',
    'py314',
)
DMYPY_FALLBACK_CODE = 2
DMYPY_MIN_TARGETS_ENV = 'DI_EFFECT_MYPY_DAEMON_MIN_TARGETS'
DMYPY_MIN_TARGETS_DEFAULT = 25
_TYPED_AST_FALLBACK_TARGET = (3, 8)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run mypy with SSOT Python target.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to type-check (defaults to full config).',
)
DAEMON_OPTION = typer.Option(
    None,
    '--daemon/--no-daemon',
    help='Use dmypy daemon for incremental speedups.',
)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    daemon: Optional[bool] = DAEMON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(paths=paths, daemon=daemon)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    target = _parse_python_version(_load_target(root))
    effective_target = target
    python_exe = _select_python_exe()
    allow_typed_ast_fallback = get_env_bool(MYPY_TYPED_AST_FALLBACK_ENV, default=True)
    if os.environ.get(MYPY_ENV_OVERRIDE):
        _probe_mypy(python_exe)
        if _requires_typed_ast(target) and not _has_typed_ast(python_exe):
            if not allow_typed_ast_fallback:
                emit_line(
                    'typed_ast is required for python_version {0}.{1}. '
                    'Install typed-ast or set {2} to a python with typed-ast installed.'.format(
                        target[0],
                        target[1],
                        MYPY_ENV_OVERRIDE,
                    ),
                    file=sys.stderr,
                )
                raise SystemExit(1)
            effective_target = _typed_ast_fallback_target(target)
            _emit_typed_ast_fallback(target, effective_target, python_exe)
    else:
        selected = None
        selected_without_typed_ast = None
        for candidate in _candidate_python_paths():
            try:
                _probe_mypy(candidate)
            except SystemExit:
                continue
            if _requires_typed_ast(target) and not _has_typed_ast(candidate):
                if selected_without_typed_ast is None:
                    selected_without_typed_ast = candidate
                continue
            selected = candidate
            break
        if selected is None:
            if (
                _requires_typed_ast(target)
                and allow_typed_ast_fallback
                and selected_without_typed_ast is not None
            ):
                selected = selected_without_typed_ast
                effective_target = _typed_ast_fallback_target(target)
                _emit_typed_ast_fallback(target, effective_target, selected)
            else:
                emit_line(
                    'No compatible python interpreter with mypy found. '
                    f'Set {MYPY_ENV_OVERRIDE} to a python with mypy and typed-ast installed.',
                    file=sys.stderr,
                )
                raise SystemExit(1)
        python_exe = selected
    env = apply_pythonpath()
    _add_warning_filter(env, 'ignore::DeprecationWarning')
    _ensure_mypy_path(env)
    explicit_paths = list(args.paths or [])
    targets = (
        _resolve_targets(root, explicit_paths) if explicit_paths else _resolve_default_targets(root)
    )
    use_daemon = _resolve_daemon(args.daemon, targets)
    return _run_mypy_targets(
        root,
        env,
        python_exe,
        targets,
        use_daemon=use_daemon,
        python_version=effective_target,
    )


# ============================================================================
# Helpers
# ============================================================================


def _load_target(root: Path) -> str:
    """Load target."""
    config = load_python_config(root)
    target = config.get('mypy') or config.get('default')
    if not target:
        emit_line('tool.di_effect.python.mypy is required', file=sys.stderr)
        raise SystemExit(1)
    return target


def _parse_python_version(value: str) -> Tuple[int, int]:
    """Parse python version."""
    parts = [int(item) for item in re.findall(r'\d+', value)[:2]]
    if not parts:
        emit_line('Invalid python version in tool.di_effect.python.mypy', file=sys.stderr)
        raise SystemExit(1)
    if len(parts) == 1:
        parts.append(0)
    return parts[0], parts[1]


def _requires_typed_ast(target: Tuple[int, int]) -> bool:
    """Return requires typed ast."""
    return target < (3, 8)


def _typed_ast_fallback_target(target: Tuple[int, int]) -> Tuple[int, int]:
    """Return fallback target when typed_ast is unavailable."""
    if target >= _TYPED_AST_FALLBACK_TARGET:
        return target
    return _TYPED_AST_FALLBACK_TARGET


def _emit_typed_ast_fallback(
    requested: Tuple[int, int],
    effective: Tuple[int, int],
    python_exe: Path,
) -> None:
    """Emit fallback notice for typed_ast-unavailable environments."""
    emit_line(
        'typed_ast unavailable for {0}; fallback mypy target {1}.{2} (requested {3}.{4}). '
        'Set {5}=0 to fail hard.'.format(
            python_exe,
            effective[0],
            effective[1],
            requested[0],
            requested[1],
            MYPY_TYPED_AST_FALLBACK_ENV,
        ),
        file=sys.stderr,
    )


def _has_typed_ast(python_exe: Path) -> bool:
    """Return whether typed ast."""
    result = run_timed_command(
        [str(python_exe), '-c', 'import typed_ast'],
    )
    return result.returncode == 0


def _python_env_executable(env_root: Path, name: str) -> Path:
    """Return python env executable."""
    if os.name == 'nt':
        return env_root / name / 'python.exe'
    return env_root / name / 'bin' / 'python'


def _normalize_root(value: Optional[Path]) -> Optional[Path]:
    """Normalize one existing root path."""
    if value is None:
        return None
    try:
        resolved = value.expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.exists() else None


def _conda_root_from_exe(path: Path) -> Optional[Path]:
    """Return conda/mamba root from one executable path."""
    name = path.name.lower()
    if not name.startswith(('conda', 'mamba', 'micromamba')):
        return None
    root = path.parent
    if root.name.lower() in ('scripts', 'condabin', 'bin'):
        root = root.parent
    return _normalize_root(root)


def _append_unique_root(roots: List[Path], candidate: Path) -> None:
    """Append one candidate root when not already present."""
    if candidate not in roots:
        roots.append(candidate)


def _candidate_env_roots_from_process_env() -> Tuple[Path, ...]:
    """Return candidate env roots derived from active conda-related env vars."""
    roots: List[Path] = []
    for key in ('CONDA_EXE', 'MAMBA_EXE', 'MICROMAMBA_EXE'):
        value = os.environ.get(key, '').strip()
        if not value:
            continue
        base = _conda_root_from_exe(Path(value))
        if base is not None:
            _append_unique_root(roots, base / 'envs')

    prefix = os.environ.get('CONDA_PREFIX', '').strip()
    if prefix:
        prefix_path = _normalize_root(Path(prefix))
        if prefix_path is not None:
            if prefix_path.parent.name.lower() == 'envs':
                _append_unique_root(roots, prefix_path.parent)
            else:
                _append_unique_root(roots, prefix_path / 'envs')

    mamba_root = os.environ.get('MAMBA_ROOT_PREFIX', '').strip()
    if mamba_root:
        root = _normalize_root(Path(mamba_root))
        if root is not None:
            _append_unique_root(roots, root / 'envs')
    return tuple(roots)


def _candidate_env_roots_from_cmd() -> Tuple[Path, ...]:
    """Return candidate env roots discovered from conda-like CLIs on PATH."""
    roots: List[Path] = []
    for exe in ('conda', 'mamba', 'micromamba'):
        if not find_executable(exe):
            continue
        try:
            result = run_timed_command([exe, 'info', '--base'])
        except OSError:
            continue
        if result.returncode != 0:
            continue
        output = str(result.stdout or '').strip()
        if not output:
            continue
        root = _normalize_root(Path(output))
        if root is not None:
            _append_unique_root(roots, root / 'envs')
    return tuple(roots)


def _candidate_env_roots() -> Tuple[Path, ...]:
    """Return candidate conda env roots for mypy interpreter discovery."""
    roots = []
    raw = os.environ.get(MYPY_CONDA_ENVS_ENV, '').strip()
    if raw:
        for token in raw.split(os.pathsep):
            candidate = token.strip()
            if not candidate:
                continue
            resolved = _normalize_root(Path(candidate))
            if resolved is not None:
                _append_unique_root(roots, resolved)

    for candidate in _candidate_env_roots_from_process_env():
        _append_unique_root(roots, candidate)

    _append_unique_root(roots, Path.home() / MYPY_ENV_ROOT)
    for rel_path in MYPY_HOME_ENV_ROOTS:
        _append_unique_root(roots, Path.home() / rel_path)

    for candidate in _candidate_env_roots_from_cmd():
        _append_unique_root(roots, candidate)
    return tuple(roots)


def _candidate_python_paths() -> Tuple[Path, ...]:
    """Return candidate python paths."""
    candidates = [Path(sys.executable)]
    for env_root in _candidate_env_roots():
        if not env_root.exists():
            continue
        for name in PREFERRED_ENV_NAMES:
            candidate = _python_env_executable(env_root, name)
            if candidate.exists():
                candidates.append(candidate)
    return tuple(dict.fromkeys(candidates))


def _select_python_exe() -> Path:
    """Select python exe."""
    override = os.environ.get(MYPY_ENV_OVERRIDE)
    if override:
        if os.path.isabs(override) or os.path.sep in override:
            path = Path(override).expanduser()
            if not path.exists():
                emit_line(f'{MYPY_ENV_OVERRIDE}={override} does not exist', file=sys.stderr)
                raise SystemExit(1)
            return path
        resolved = find_executable(override)
        if resolved:
            return Path(resolved)
        emit_line(
            f'{MYPY_ENV_OVERRIDE}={override} does not exist and is not on PATH',
            file=sys.stderr,
        )
        raise SystemExit(1)
    return Path(sys.executable)


def _probe_mypy(python_exe: Path) -> None:
    """Return probe mypy."""
    result = run_timed_command(
        [str(python_exe), '-m', 'mypy', '--version'],
    )
    if result.returncode != 0:
        combined = (result.stdout or '') + (result.stderr or '')
        if 'typed_ast' in combined:
            return
        emit_line(
            'mypy is not available for the selected interpreter. '
            f'Set {MYPY_ENV_OVERRIDE} to a python with mypy installed.',
            file=sys.stderr,
        )
        raise SystemExit(1)


def _add_warning_filter(env: dict, filter_spec: str) -> None:
    """Add a PYTHONWARNINGS filter without dropping existing values."""
    current = env.get('PYTHONWARNINGS', '')
    if not current:
        env['PYTHONWARNINGS'] = filter_spec
        return
    parts = [item.strip() for item in current.split(',') if item.strip()]
    if filter_spec in parts:
        return
    env['PYTHONWARNINGS'] = ','.join([filter_spec, *parts])


def _ensure_mypy_path(env: dict) -> None:
    """Ensure MYPYPATH includes the repo python path."""
    if env.get('MYPYPATH'):
        return
    pythonpath = env.get('PYTHONPATH')
    if pythonpath:
        env['MYPYPATH'] = pythonpath


def _resolve_default_targets(root: Path) -> List[str]:
    """Resolve default targets from changed package Python files when available."""
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return []
    package_changed: List[Path] = []
    for item in changed:
        normalized = str(item or '').strip().replace('\\', '/')
        if not normalized.startswith('packages/'):
            continue
        if not normalized.endswith(('.py', '.pyi')):
            continue
        package_changed.append(Path(normalized))
    return _resolve_targets(root, package_changed)


def _run_mypy_targets(
    root: Path,
    env: dict,
    python_exe: Path,
    targets: List[str],
    *,
    use_daemon: bool,
    python_version: Tuple[int, int],
) -> int:
    """Run mypy once or in stable package batches for changed-file mode."""
    batches = _mypy_target_batches(targets, use_daemon=use_daemon)
    exit_code = 0
    for batch in batches:
        code = _run_mypy(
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


def _mypy_target_batches(targets: List[str], *, use_daemon: bool) -> List[List[str]]:
    """Return mypy batches that avoid oversized multi-package changed-file runs."""
    if not targets:
        return [[]]
    if use_daemon:
        return [targets]
    batches = batch_python_targets_by_package(targets)
    return batches or [targets]


def _run_mypy(
    root: Path,
    env: dict,
    python_exe: Path,
    targets: List[str],
    *,
    use_daemon: bool,
    python_version: Tuple[int, int],
) -> int:
    """Run mypy."""
    python_exe_arg = python_exe.as_posix()
    if use_daemon:
        if not targets:
            emit_line(
                'dmypy requested without targets; falling back to full mypy.', file=sys.stderr
            )
        elif _probe_dmypy(python_exe):
            code, fallback = _run_dmypy(root, env, python_exe, targets, python_version)
            if not fallback:
                return code
            emit_line('dmypy failed; falling back to mypy.', file=sys.stderr)
        else:
            emit_line('dmypy not available; falling back to mypy.', file=sys.stderr)
    result = run_command(
        [
            python_exe_arg,
            '-m',
            'mypy',
            '--python-version',
            f'{python_version[0]}.{python_version[1]}',
            *targets,
        ],
        cwd=root,
        env=env,
    )
    return result.returncode


def _resolve_targets(root: Path, paths: List[Path]) -> List[str]:
    """Resolve targets."""
    if not paths:
        return []
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        resolved = normalize_path(path, root)
        if resolved.is_dir():
            candidates = iter_repo_paths_by_suffix(resolved, suffixes=['.py', '.pyi'])
        elif resolved.suffix.lower() in {'.py', '.pyi'}:
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            expanded.append(candidate)
    targets: List[str] = []
    for candidate in expanded:
        try:
            targets.append(candidate.relative_to(root).as_posix())
        except ValueError:
            targets.append(str(candidate))
    return targets


def _resolve_daemon(daemon: Optional[bool], targets: List[str]) -> bool:
    """Resolve daemon."""
    if daemon is not None:
        return daemon
    raw = get_env('DI_EFFECT_MYPY_DAEMON', default=None)
    if raw is not None:
        return get_env_bool('DI_EFFECT_MYPY_DAEMON', default=False)
    min_targets = _resolve_dmypy_min_targets()
    return len(targets) >= min_targets


def _resolve_dmypy_min_targets() -> int:
    """Resolve dmypy min targets."""
    raw = get_env(DMYPY_MIN_TARGETS_ENV, default=None)
    if raw is None:
        return DMYPY_MIN_TARGETS_DEFAULT
    try:
        value = int(raw)
    except ValueError:
        emit_line(
            f'{DMYPY_MIN_TARGETS_ENV} must be an integer; '
            f'using default {DMYPY_MIN_TARGETS_DEFAULT}.',
            file=sys.stderr,
        )
        return DMYPY_MIN_TARGETS_DEFAULT
    if value < 1:
        return 1
    return value


def _probe_dmypy(python_exe: Path) -> bool:
    """Probe dmypy."""
    result = run_timed_command(
        [str(python_exe), '-m', 'mypy.dmypy', '--version'],
    )
    return result.returncode == 0


def _run_dmypy(
    root: Path,
    env: dict,
    python_exe: Path,
    targets: List[str],
    python_version: Tuple[int, int],
) -> Tuple[int, bool]:
    """Run dmypy."""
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
    result = run_timed_command(command, cwd=root, env=env)
    combined = (result.stdout or '') + (result.stderr or '')
    if result.returncode == 0:
        if combined:
            sys.stdout.write(combined)
        return 0, False
    if result.returncode == DMYPY_FALLBACK_CODE:
        if combined:
            emit_line(combined.strip(), file=sys.stderr)
        return result.returncode, True
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    return result.returncode, False


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
