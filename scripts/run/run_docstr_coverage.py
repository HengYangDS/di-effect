"""Run docstr-coverage with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import resolve_config_path
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / DOCSTR_COVERAGE_CONFIG
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'quality' / 'docstr-coverage.txt'
DOCSTR_COVERAGE_CACHE_ENABLE_ENV = 'DI_EFFECT_DOCSTR_COVERAGE_CACHE'
DOCSTR_COVERAGE_CACHE_PATH_ENV = 'DI_EFFECT_DOCSTR_COVERAGE_CACHE_PATH'
DOCSTR_COVERAGE_CACHE_VERSION = 1
DOCSTR_COVERAGE_DEFAULT_CACHE_PATH = Path('var/cache/quality/docstr-coverage.json')
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run docstr-coverage with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--docstr-config',
    help='docstr-coverage config path.',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output report path (stdout is captured to this file).',
)
_PATHS_ARG = typer.Argument(
    None,
    help='Paths to scan (overrides config paths).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = _PATHS_ARG,
    config: Path = _CONFIG_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        paths=paths,
        config=config,
        output=output,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute docstr-coverage with prepared arguments."""
    config_file = resolve_config_path(args.config, root=SCRIPT_ROOT)
    if not config_file:
        return 1

    env = dict(os.environ)
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    env.setdefault('PYTHONUTF8', '1')

    output_path = ensure_output_file(args.output) if args.output else None
    cache_enabled = resolve_cache_enabled(
        value=None,
        env_name=DOCSTR_COVERAGE_CACHE_ENABLE_ENV,
        default=False,
    )
    cache_path = (
        resolve_cache_path(
            root=SCRIPT_ROOT,
            value=None,
            env_name=DOCSTR_COVERAGE_CACHE_PATH_ENV,
            default_path=DOCSTR_COVERAGE_DEFAULT_CACHE_PATH,
        )
        if cache_enabled and args.paths
        else None
    )
    cache_entries = (
        load_cache_entries(cache_path, expected_version=DOCSTR_COVERAGE_CACHE_VERSION)
        if cache_path is not None
        else None
    )
    fingerprint = (
        _compute_fingerprint(config_file, args.paths, SCRIPT_ROOT)
        if cache_entries is not None and args.paths
        else None
    )
    cache_key = _cache_key(config_file, args.paths)
    cached = cache_entries.get(cache_key, {}) if cache_entries is not None else {}
    if not cached and cache_entries is not None and args.paths:
        cached = cache_entries.get(_cache_key(config_file), {})
    if (
        fingerprint
        and isinstance(cached, dict)
        and cached.get('fingerprint') == fingerprint
        and (output_path is None or output_path.exists())
    ):
        emit_check_skip('Docstring coverage', reason='cache hit')
        if output_path:
            emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
        return 0

    command = _resolve_docstr_coverage_command()
    if not command:
        return 1

    try:
        with _resolve_command_config(config_file, paths=args.paths) as command_config:
            args_list = [command, '--config', str(command_config)]
            if args.paths:
                args_list.extend([str(path) for path in args.paths])
            if output_path:
                with open_text(output_path, mode='w', encoding='utf-8', newline='\n') as handle:
                    result = _run_with_stdout(args_list, env=env, cwd=SCRIPT_ROOT, handle=handle)
                if result == 0 and cache_entries is not None and fingerprint:
                    _update_cache(
                        cache_path,
                        cache_entries,
                        config_file,
                        args.paths,
                        fingerprint,
                    )
                emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
                return result
            result = run_labeled_command(
                'Running docstr-coverage', args_list, cwd=SCRIPT_ROOT, env=env
            )
            if result == 0 and cache_entries is not None and fingerprint:
                _update_cache(
                    cache_path,
                    cache_entries,
                    config_file,
                    args.paths,
                    fingerprint,
                )
            return result
    except OSError as exc:
        emit_line(f'Error: {exc}')
        return 1


# ============================================================================
# Helpers
# ============================================================================


@contextmanager
def _resolve_command_config(config_file: Path, *, paths: Optional[List[Path]]) -> Iterator[Path]:
    """Yield a config file path that lets explicit CLI targets control scope."""
    if not paths:
        yield config_file
        return

    with tempfile.TemporaryDirectory(prefix='di-docstr-coverage-') as temp_dir_raw:
        scoped_config = Path(temp_dir_raw) / config_file.name
        write_text(
            scoped_config,
            _strip_top_level_paths_block(read_text(config_file, encoding='utf-8')),
            encoding='utf-8',
        )
        yield scoped_config


def _strip_top_level_paths_block(raw: str) -> str:
    """Remove the top-level ``paths`` block so CLI path args can scope the scan."""
    output: List[str] = []
    skipping_paths = False
    for line in raw.splitlines(keepends=True):
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if not skipping_paths and indent == 0 and stripped.startswith('paths:'):
            skipping_paths = True
            continue
        if skipping_paths:
            if not stripped.strip() or stripped.startswith(('#', '-')) or indent > 0:
                continue
            skipping_paths = False
        output.append(line)
    return ''.join(output)


def _run_with_stdout(command: List[str], *, env: dict, cwd: Path, handle) -> int:
    """Run a command and direct stdout to an open file handle."""
    return run_command(command, cwd=cwd, env=env, stdout=handle).returncode


def _resolve_docstr_coverage_command() -> Optional[str]:
    """Resolve one usable docstr-coverage executable for the active interpreter context."""
    resolved = find_executable('docstr-coverage')
    if resolved:
        return resolved
    executable_dir = Path(sys.executable).resolve().parent
    for candidate_name in ('docstr-coverage.exe', 'docstr-coverage', 'docstr-coverage.cmd'):
        candidate = executable_dir / candidate_name
        if candidate.is_file():
            return str(candidate)
    return require_executable(
        'docstr-coverage',
        install_hint='Install docstr-coverage first.',
    )


def _cache_key(config_file: Path, paths: Optional[List[Path]] = None) -> str:
    """Return cache key for one docstr-coverage config plus optional scoped targets."""
    config_key = config_file.resolve().as_posix()
    if not paths:
        return config_key
    normalized = sorted(str(path).replace('\\', '/') for path in paths)
    scope_digest = hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()
    return '{0}::{1}'.format(config_key, scope_digest)


def _safe_resolve(path: Path) -> Path:
    """Resolve paths with Windows long-path handling."""
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if os.name != 'nt':
        return resolved
    path_text = str(resolved)
    if path_text.startswith('\\\\?\\') or len(path_text) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if path_text.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_text.lstrip('\\'))
    return Path('\\\\?\\' + path_text)


def _compute_fingerprint(
    config_file: Path,
    paths: Optional[List[Path]],
    root: Path,
) -> Optional[str]:
    """Return a fingerprint for one scoped docstr-coverage invocation."""
    if not paths:
        return None
    try:
        config_stat = config_file.stat()
    except OSError:
        return None
    tokens = [
        '{0}:{1}:{2}'.format(
            config_file.resolve().as_posix(),
            config_stat.st_mtime_ns,
            config_stat.st_size,
        )
    ]
    for raw in sorted(paths, key=str):
        candidate = raw if raw.is_absolute() else root / raw
        resolved = _safe_resolve(candidate)
        try:
            stat = resolved.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(resolved.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path],
    cache_entries: dict,
    config_file: Path,
    paths: Optional[List[Path]],
    fingerprint: str,
) -> None:
    """Persist one successful docstr-coverage fingerprint."""
    if cache_path is None:
        return
    cache_entries[_cache_key(config_file, paths)] = {'fingerprint': fingerprint}
    save_cache_entries(
        path=cache_path,
        entries=cache_entries,
        version=DOCSTR_COVERAGE_CACHE_VERSION,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
