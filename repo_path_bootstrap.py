"""Repo path bootstrap helpers.

Responsibility: add the current checkout root and package src paths to sys.path,
dispatch thin direct-entrypoint wrappers into canonical target modules, and
back the public `di-effect ...` command plane from a bare checkout.
Usage: import from root startup hooks such as conftest, sitecustomize, or
direct script entrypoints; the public launcher delegates here for
bootstrap-safe bare-repo command dispatch.
Boundary: mutates only local interpreter import paths and canonical module
dispatch; no external commands or user I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
import os
import re
import shutil
import sys
from importlib import import_module
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

# Keep startup imports from writing repo-root bytecode before pycache routing is active.
sys.dont_write_bytecode = True
_HOST_ENV_HANDOFF_ENV = 'DI_EFFECT_BOOTSTRAP_HOST_ENV_HANDOFF'
_DISABLE_HOST_ENV_HANDOFF_ENV = 'DI_EFFECT_BOOTSTRAP_DISABLE_HOST_ENV_HANDOFF'
_PACKAGE_METADATA_POLICY_REL = Path('.config/tooling/repo/package_metadata.toml')
_RUNTIME_BOOTSTRAP_ATTR = 'bootstrap_entrypoint'
_RUNTIME_BOOTSTRAP_MODULE = 'di_effect_tooling.repo.runtime.entrypoints.bootstrap'
_PYCACHE_ENV = 'PYTHONPYCACHEPREFIX'
_PYTHONDONTWRITEBYTECODE_ENV = 'PYTHONDONTWRITEBYTECODE'
_PUBLIC_COMMAND_PLANE_PROG = 'di-effect'
_PUBLIC_COMMAND_PLANE_ENV_PROG = 'di-effect env'
_PUBLIC_COMMAND_PLANE_ENV_INSTALL_PROG = 'di-effect env install'
_PACKAGE_SECTION_HEADER = '[[package]]'
_PACKAGE_NAME_PATTERN = re.compile(r'^\s*name\s*=\s*"([^"]+)"')
_PACKAGE_DISPOSITION_PATTERN = re.compile(r'^\s*disposition\s*=\s*"([^"]+)"')
_ROOT_PYCACHE_DIRNAME = '__pycache__'
_TRANSIENT_ROOT_PYCACHE_PREFIXES = ('sitecustomize.', 'repo_path_bootstrap.')
_PYCACHE_SUFFIX = '.pyc'
_HOST_ENV_BOOTSTRAP_CANONICAL_ENTRYPOINTS = frozenset(
    (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py',
    )
)
_HOST_ENV_BOOTSTRAP_ENTRYPOINTS = _HOST_ENV_BOOTSTRAP_CANONICAL_ENTRYPOINTS
_ENV_GROUP = 'env'
_ENV_HELP_TOKENS = frozenset(('-h', '--help'))
_ENV_HOST_COMMANDS = frozenset(('apply', 'doctor', 'python'))

# ============================================================================
# Public API
# ============================================================================


def repo_package_src_paths(repo_root: Path) -> List[Path]:
    """Return package src paths under one repo root."""
    root = repo_root.resolve()
    packages_dir = root / 'packages'
    if not packages_dir.is_dir():
        return []

    paths: List[Path] = []
    for entry in _iter_package_dirs(root, packages_dir):
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths


def bootstrap_repo_paths(repo_root: Path) -> None:
    """Prepend one repo root and its package src paths to sys.path."""
    root = repo_root.resolve()
    _configure_pycache_prefix(root)
    root_value = str(root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)

    for src in repo_package_src_paths(root):
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)


def resolve_entrypoint_repo_root(script_path: Path) -> Path:
    """Resolve the nearest repo root for one direct script entrypoint path."""
    resolved = script_path.resolve()
    current = resolved.parent if resolved.is_file() else resolved
    for candidate in (current, *current.parents):
        if (candidate / 'repo_path_bootstrap.py').is_file():
            return candidate
    message = 'Unable to locate repo root for entrypoint: {0}'.format(script_path)
    raise RuntimeError(message)


def bootstrap_entrypoint(script_path: Path) -> Path:
    """Bootstrap one direct entrypoint and delegate to the runtime bootstrap kernel."""
    resolved_script_path = Path(script_path).resolve()
    repo_root = resolve_entrypoint_repo_root(resolved_script_path)
    _remove_entrypoint_script_dir(resolved_script_path, repo_root)
    bootstrap_repo_paths(repo_root)
    _maybe_handoff_to_host_env(resolved_script_path, repo_root)
    return _delegate_runtime_bootstrap_entrypoint(repo_root)


def run_module_main(
    script_path: Path,
    target_module: str,
    *main_args: object,
    main_attr: str = 'main',
    **main_kwargs: object,
) -> int:
    """Bootstrap one thin wrapper, import its target module, and call ``main()``."""
    resolved_script_path = Path(script_path).resolve()
    bootstrap_entrypoint(resolved_script_path)
    module = import_module(target_module)
    target_main = getattr(module, main_attr)
    if 'prog' not in main_kwargs and 'prog' in inspect.signature(target_main).parameters:
        prog = _command_plane_prog(target_module)
        if prog:
            main_kwargs = {**main_kwargs, 'prog': prog}
    return target_main(*main_args, **main_kwargs)


def is_transient_root_pycache(path: Path) -> bool:
    """Return whether one root ``__pycache__`` only holds startup bytecode."""
    if path.name != _ROOT_PYCACHE_DIRNAME or not path.is_dir():
        return False
    try:
        children = sorted(path.iterdir())
    except OSError:
        return False
    if not children:
        return True
    return all(_is_transient_root_pycache_entry(child) for child in children)


def cleanup_root_pycache(
    repo_root: Path,
    *,
    remove_all: bool = False,
) -> bool:
    """Remove startup bytecode residue from one repo-root ``__pycache__``."""
    candidate = repo_root.resolve() / _ROOT_PYCACHE_DIRNAME
    if not candidate.exists():
        return False
    if not candidate.is_dir():
        return _unlink_root_pycache_file(candidate)
    if remove_all:
        shutil.rmtree(candidate, ignore_errors=True)
        return not candidate.exists()
    removed_any = _remove_transient_root_pycache_entries(candidate)
    return _remove_empty_root_pycache_dir(candidate) or removed_any


# ============================================================================
# Private Helpers
# ============================================================================


def _is_transient_root_pycache_entry(path: Path) -> bool:
    """Return whether one root ``__pycache__`` child is startup bytecode."""
    return (
        path.is_file()
        and path.name.endswith(_PYCACHE_SUFFIX)
        and path.name.startswith(_TRANSIENT_ROOT_PYCACHE_PREFIXES)
    )


def _unlink_root_pycache_file(path: Path) -> bool:
    """Remove one root ``__pycache__`` file artifact."""
    try:
        path.unlink()
    except OSError:
        return False
    return True


def _remove_transient_root_pycache_entries(pycache_dir: Path) -> bool:
    """Remove startup bytecode entries from one root ``__pycache__`` directory."""
    try:
        children = sorted(pycache_dir.iterdir())
    except OSError:
        return False
    removed_any = False
    for child in children:
        if not _is_transient_root_pycache_entry(child):
            continue
        if not _unlink_root_pycache_file(child):
            return False
        removed_any = True
    return removed_any


def _remove_empty_root_pycache_dir(pycache_dir: Path) -> bool:
    """Remove one empty root ``__pycache__`` directory."""
    try:
        next(pycache_dir.iterdir())
    except StopIteration:
        try:
            pycache_dir.rmdir()
        except OSError:
            return False
        return True
    except OSError:
        return False
    return False


def _remove_entrypoint_script_dir(script_path: Path, repo_root: Path) -> None:
    """Drop one direct-entrypoint script directory from ``sys.path`` when inside the repo.

    Notes:
        Direct path execution adds the script's parent directory to ``sys.path`` ahead of
        site-packages. That can shadow third-party dependencies with sibling folders that reuse
        importable package names. Canonical imports should resolve through the repo root and
        tracked package ``src`` paths instead.
    """
    script_parent = script_path.resolve().parent
    if script_parent == repo_root.resolve():
        return
    script_parent_value = str(script_parent)
    sys.path[:] = [path for path in sys.path if path != script_parent_value]


def _command_plane_prog(target_module: str) -> str:
    """Return the stable ``di-effect ...`` surface for one delegated target module."""
    try:
        resolve_spec = import_module(
            'di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup'
        ).resolve_command_plane_command_spec_for_module
    except ImportError:
        return ''
    spec = resolve_spec(target_module)
    if spec is None:
        return ''
    return 'di-effect {0}'.format(' '.join(spec.path))


def _delegate_runtime_bootstrap_entrypoint(repo_root: Path) -> Path:
    """Delegate direct-entrypoint bootstrap to the package runtime kernel."""
    runtime_bootstrap = getattr(
        import_module(_RUNTIME_BOOTSTRAP_MODULE),
        _RUNTIME_BOOTSTRAP_ATTR,
    )
    return runtime_bootstrap(repo_root)


def _maybe_handoff_to_host_env(script_path: Path, repo_root: Path) -> None:
    """Re-exec one direct script entrypoint inside the canonical host env when ready."""
    if not _should_handoff_to_host_env(script_path, repo_root):
        return
    status = _load_host_env_status(repo_root)
    if status is None or not bool(getattr(status, 'ready', False)):
        return
    python_path = str(getattr(status, 'python_path', '') or '').strip()
    if not python_path or _active_python_matches(python_path):
        return
    _exec_entrypoint_in_host_env(python_path)


def _should_handoff_to_host_env(script_path: Path, repo_root: Path) -> bool:
    """Return whether the current process should hand off one direct script entrypoint."""
    if os.environ.get(_HOST_ENV_HANDOFF_ENV) == '1':
        return False
    if os.environ.get(_DISABLE_HOST_ENV_HANDOFF_ENV) == '1':
        return False
    if _is_host_env_bootstrap_entrypoint(script_path, repo_root):
        return False
    return _is_direct_entrypoint_execution(script_path)


def _load_host_env_status(repo_root: Path):
    """Return the canonical host-env status when bootstrap-safe imports are available."""
    try:
        from di_effect_tooling.repo.host_env.management import doctor_host_env
    except ImportError:  # pragma: no cover - defensive bootstrap fallback
        return None
    try:
        return doctor_host_env(repo_root)
    except (
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
    ):  # pragma: no cover - defensive bootstrap fallback
        return None


def _active_python_matches(python_path: str) -> bool:
    """Return whether the active interpreter already matches one target Python path."""
    return Path(sys.executable).expanduser().resolve() == Path(python_path).expanduser().resolve()


def _exec_entrypoint_in_host_env(python_path: str) -> None:
    """Replace the current process with the canonical host-env interpreter."""
    env = dict(os.environ)
    env[_HOST_ENV_HANDOFF_ENV] = '1'
    os.execve(python_path, [python_path, *sys.argv], env)  # noqa: S606


def _is_direct_entrypoint_execution(script_path: Path) -> bool:
    """Return whether the current process launched one script by path."""
    main_module = sys.modules.get('__main__')
    if getattr(main_module, '__spec__', None) is not None:
        return False
    main_file = getattr(main_module, '__file__', None)
    if not main_file:
        return False
    if not sys.argv:
        return False
    argv0 = str(sys.argv[0] or '').strip()
    if not argv0 or argv0 == '-c':
        return False
    resolved_script = script_path.resolve()
    return (
        Path(argv0).expanduser().resolve() == resolved_script
        and Path(main_file).expanduser().resolve() == resolved_script
    )


def _is_host_env_bootstrap_entrypoint(script_path: Path, repo_root: Path) -> bool:
    """Return whether one path owns host-env bootstrap, including residue wrappers."""
    try:
        relative_path = script_path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return False
    return relative_path in _HOST_ENV_BOOTSTRAP_ENTRYPOINTS


def _configure_pycache_prefix(repo_root: Path) -> None:
    """Route bytecode artifacts into the repo-local cache root when possible."""
    if sys.version_info >= (3, 14):
        sys.dont_write_bytecode = True
        os.environ.setdefault(_PYTHONDONTWRITEBYTECODE_ENV, '1')
        return
    if not hasattr(sys, 'pycache_prefix'):
        sys.dont_write_bytecode = True
        os.environ.setdefault(_PYTHONDONTWRITEBYTECODE_ENV, '1')
        return
    if sys.pycache_prefix:
        os.environ.setdefault(_PYCACHE_ENV, sys.pycache_prefix)
        sys.dont_write_bytecode = False
        return

    current = os.environ.get(_PYCACHE_ENV, '').strip()
    if current:
        try:
            Path(current).mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        try:
            sys.pycache_prefix = current
        except (AttributeError, TypeError, ValueError):
            return
        sys.dont_write_bytecode = False
        return

    target = repo_root / 'var' / 'cache' / 'pycache'
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    os.environ.setdefault(_PYCACHE_ENV, str(target))
    try:
        sys.pycache_prefix = str(target)
    except (AttributeError, TypeError, ValueError):
        return
    sys.dont_write_bytecode = False


def _iter_package_dirs(repo_root: Path, packages_dir: Path) -> List[Path]:
    """Return tracked package directories in canonical order when policy exists."""
    topology_order = _tracked_package_order(repo_root)
    if topology_order is None:
        return [entry for entry in sorted(packages_dir.iterdir()) if entry.is_dir()]

    package_dirs: List[Path] = []
    for package_name in topology_order:
        candidate = packages_dir / package_name
        if candidate.is_dir():
            package_dirs.append(candidate)
    return package_dirs


def _tracked_package_order(repo_root: Path) -> Optional[List[str]]:
    """Return keep-package order from package metadata policy when available."""
    policy_path = repo_root / _PACKAGE_METADATA_POLICY_REL
    if not policy_path.is_file():
        return None
    try:
        lines = policy_path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return None

    keep_packages: List[str] = []
    current_name: Optional[str] = None
    current_disposition: Optional[str] = None
    for raw_line in lines:
        line = raw_line.strip()
        if line == _PACKAGE_SECTION_HEADER:
            _append_keep_package(keep_packages, current_name, current_disposition)
            current_name = None
            current_disposition = None
            continue
        name_match = _PACKAGE_NAME_PATTERN.match(line)
        if name_match is not None:
            current_name = name_match.group(1).strip()
            continue
        disposition_match = _PACKAGE_DISPOSITION_PATTERN.match(line)
        if disposition_match is not None:
            current_disposition = disposition_match.group(1).strip()
    _append_keep_package(keep_packages, current_name, current_disposition)
    return keep_packages


def _append_keep_package(
    packages: List[str],
    name: Optional[str],
    disposition: Optional[str],
) -> None:
    """Append one tracked package when the current section disposition is keep."""
    if not name or disposition != 'keep':
        return
    packages.append(name)


def _run_bootstrap_env_command(tokens: Sequence[str]) -> int:
    """Dispatch one bootstrap-safe env command without importing Typer."""
    if not tokens or tokens[0] in _ENV_HELP_TOKENS:
        _emit_bootstrap_env_usage()
        return 0
    command = str(tokens[0] or '').strip()
    if command in _ENV_HOST_COMMANDS:
        return _run_bootstrap_host_env_control(tokens)
    if command == 'install':
        return _run_bootstrap_requirements_control(tokens[1:])
    sys.stderr.write('Unknown bootstrap env command: {0}\n'.format(command or '<empty>'))
    _emit_bootstrap_env_usage()
    return 2


def _run_bootstrap_host_env_control(tokens: Sequence[str]) -> int:
    """Dispatch one bootstrap-safe host-env control command."""
    from di_effect_tooling.repo.host_env import control as host_env_control

    return host_env_control.main(tokens, prog=_PUBLIC_COMMAND_PLANE_ENV_PROG)


def _run_bootstrap_requirements_control(tokens: Sequence[str]) -> int:
    """Dispatch one bootstrap-safe requirements-install command."""
    from di_effect_tooling.repo.requirements import control as requirements_control

    return requirements_control.main(tokens, prog=_PUBLIC_COMMAND_PLANE_ENV_INSTALL_PROG)


def _run_public_command_plane(tokens: Sequence[str]) -> int:
    """Dispatch one prepared-env command through the public Typer command plane."""
    try:
        from di_effect_cli.doctor.runtime.app import build_app
        from di_effect_tooling.cli.runtime_support.entrypoint import typer
    except ImportError as exc:
        sys.stderr.write(
            'Public command plane unavailable ({0}). Run "{1} apply" first.\n'.format(
                exc,
                _PUBLIC_COMMAND_PLANE_ENV_PROG,
            )
        )
        return 1
    app = build_app()
    click_command = typer.main.get_command(app)
    try:
        result = click_command.main(
            args=list(tokens),
            prog_name=_PUBLIC_COMMAND_PLANE_PROG,
            standalone_mode=False,
        )
    except SystemExit as exc:
        return _normalize_exit_code(exc.code)
    return _normalize_exit_code(result)


def _normalize_exit_code(value: object) -> int:
    """Normalize one CLI exit-code payload into an integer."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    return 1


def _emit_bootstrap_usage() -> None:
    """Print the root bootstrap usage summary."""
    sys.stdout.write(
        '\n'.join(
            (
                'usage: {0} <command> [args ...]'.format(_PUBLIC_COMMAND_PLANE_PROG),
                '',
                'bootstrap-safe commands:',
                '  {0} apply'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} doctor'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} python [--ensure]'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} [requirements options]'.format(_PUBLIC_COMMAND_PLANE_ENV_INSTALL_PROG),
                '',
                'other commands are forwarded to the public `di-effect` command plane after',
                'repo imports are bootstrapped.',
                '',
            )
        )
    )


def _emit_bootstrap_env_usage() -> None:
    """Print bootstrap-safe env usage."""
    sys.stdout.write(
        '\n'.join(
            (
                'usage: {0} <apply|doctor|python|install> [args ...]'.format(
                    _PUBLIC_COMMAND_PLANE_ENV_PROG
                ),
                '',
                'examples:',
                '  {0} doctor'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} apply'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} python --ensure'.format(_PUBLIC_COMMAND_PLANE_ENV_PROG),
                '  {0} --group dev'.format(_PUBLIC_COMMAND_PLANE_ENV_INSTALL_PROG),
                '',
            )
        )
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the root bootstrap command plane."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    bootstrap_repo_paths(Path(__file__).resolve().parent)
    if not tokens or tokens[0] in _ENV_HELP_TOKENS:
        _emit_bootstrap_usage()
        return 0
    if tokens[0] == _ENV_GROUP:
        return _run_bootstrap_env_command(tokens[1:])
    return _run_public_command_plane(tokens)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
