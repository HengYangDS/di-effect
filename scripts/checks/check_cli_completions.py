"""Check that CLI completion scripts are up to date."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._cli_inventory import build_cli_inventory
from scripts._shared._cli_inventory import is_cli_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import package_module_path
from scripts._shared._script_utils import repo_root
from scripts._shared._tooling import build_module_command
from scripts._shared._tooling import run_command
from scripts.generate.generate_completions import _normalize_targets

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CLI_COMPLETIONS_CACHE_ENV = 'DI_EFFECT_CLI_COMPLETIONS_CACHE'
CLI_COMPLETIONS_CACHE_PATH_ENV = 'DI_EFFECT_CLI_COMPLETIONS_CACHE_PATH'
CLI_COMPLETIONS_CACHE_VERSION = 1
CLI_COMPLETIONS_CACHE_DEFAULT = Path('var/cache/cli_completions.json')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check CLI completion scripts.', add_completion=False)

OUTPUT_DIR_OPT = typer.Option(
    'var/artifacts/completions',
    '--output-dir',
    help='Completion output directory.',
)

SHELLS_OPT = typer.Option(
    None,
    '--shell',
    help='Shells to generate (repeat or comma-separated).',
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI script files or directories to limit completion checks.',
)

CACHE_OPTION = typer.Option(
    None,
    '--cache/--no-cache',
    help='Use cache to skip completion checks when unchanged.',
)

CACHE_PATH_OPTION = typer.Option(
    None,
    '--cache-path',
    help='Cache file path override.',
)


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = OUTPUT_DIR_OPT,
    shells: Optional[List[str]] = SHELLS_OPT,
    paths: List[Path] = PATHS_ARGUMENT,
    cache: Optional[bool] = CACHE_OPTION,
    cache_path: Optional[str] = CACHE_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        output_dir=output_dir,
        shells=shells,
        paths=paths,
        cache=cache,
        cache_path=cache_path,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args) -> int:
    """Run."""
    root = repo_root()
    output_root = Path(args.output_dir)
    use_check = _has_outputs(output_root)
    command = build_module_command(
        'scripts.generate.generate_completions',
        '--output-dir',
        args.output_dir,
    )
    if use_check:
        command.append('--check')
    if args.shells:
        for shell in args.shells:
            command.extend(['--shell', shell])
    if args.paths:
        for path in args.paths:
            command.append(str(path))
    cache_enabled = _resolve_cache_enabled(args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(root, args.paths)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('CLI completions cache hit; skipping.')
                return 0

    result = run_command(command, cwd=root)
    if cache_enabled and cache_entries is not None and fingerprint and result.returncode == 0:
        _update_cache(cache_path, cache_entries, fingerprint)
    return result.returncode


def _has_outputs(path: Path) -> bool:
    """Return whether outputs."""
    if not path.exists():
        return False
    return bool(iter_paths_by_glob(path, ['*'], limit=1))


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    if value is not None:
        return value
    raw = os.environ.get(CLI_COMPLETIONS_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(CLI_COMPLETIONS_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / CLI_COMPLETIONS_CACHE_DEFAULT).resolve()


def _cache_key() -> str:
    return 'cli_completions'


def _load_cache(path: Path) -> dict:
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cache(path: Path, entries: dict) -> None:
    payload = {'version': CLI_COMPLETIONS_CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _collect_cli_files(root: Path, paths: List[Path]) -> List[Path]:
    if paths:
        return _collect_cli_files_for_paths(root, paths)
    return _collect_cli_files_from_inventory(root)


def _collect_cli_files_from_inventory(root: Path) -> List[Path]:
    filtered = build_cli_inventory(root)
    files: List[Path] = []
    seen = set()
    cli_package_root = package_module_path('di-effect-cli', root)
    for entry in filtered:
        if entry.source == 'di_effect_cli.doctor':
            for path in iter_repo_paths_by_suffix(
                cli_package_root, paths=[cli_package_root], suffixes=['.py']
            ):
                resolved = path.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                files.append(path)
            continue
        if not entry.source.endswith('.py'):
            continue
        path = (root / entry.source).resolve()
        if not path.exists() or not path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        files.append(path)
    return files


def _collect_cli_files_for_paths(root: Path, paths: List[Path]) -> List[Path]:
    resolved_paths = [normalize_path(Path(raw), root) for raw in paths]
    targets, include_cli_package = _normalize_targets(root, resolved_paths)
    files: List[Path] = []
    seen = set()
    cli_package_root = package_module_path('di-effect-cli', root)

    if include_cli_package:
        _add_paths(files, seen, _iter_cli_package_files(cli_package_root))

    for target, is_dir in targets:
        target_path = (root / target).resolve()
        _add_paths(
            files,
            seen,
            _iter_cli_target_files(target_path, is_dir, target.endswith('.py')),
        )

    return files


def _iter_cli_package_files(cli_package_root: Path) -> List[Path]:
    return list(
        iter_repo_paths_by_suffix(cli_package_root, paths=[cli_package_root], suffixes=['.py'])
    )


def _iter_cli_target_files(target_path: Path, is_dir: bool, is_python_file: bool) -> List[Path]:
    if is_dir:
        return [
            path
            for path in iter_repo_paths_by_suffix(
                target_path, paths=[target_path], suffixes=['.py']
            )
            if is_cli_script(path)
        ]
    if not is_python_file or not target_path.exists() or not target_path.is_file():
        return []
    return [target_path] if is_cli_script(target_path) else []


def _add_paths(files: List[Path], seen: set, paths: List[Path]) -> None:
    for path in paths:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        files.append(path)


def _compute_fingerprint(root: Path, paths: List[Path]) -> Optional[str]:
    files = _collect_cli_files(root, paths)
    if not files:
        return None
    tokens = []
    for path in sorted(files):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(cache_path: Optional[Path], cache_entries: dict, fingerprint: str) -> None:
    if cache_path is None:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
