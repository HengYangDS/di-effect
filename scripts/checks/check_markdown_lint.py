"""Run markdownlint-cli2 against Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_CONFIG = MARKDOWNLINT_CONFIG
CACHE_ENV = 'DI_EFFECT_MARKDOWN_LINT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_LINT_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/markdownlint.json')
_WINDOWS_LONG_PATH_THRESHOLD = 248
LEGACY_CONFIGS = [
    Path('.config/lint/markdown.markdownlint-cli2.yaml'),
    Path('.config/lint/.markdownlint-cli2.yaml'),
    Path('.config/lint/.markdownlint-cli2.jsonc'),
    Path('.config/lint/markdownlint-cli2.yaml'),
    Path('.config/lint/md.markdownlint-cli2.yaml'),
    Path('.config/lint/markdownlint-cli2.jsonc'),
    Path('.config/lint/markdown.markdownlint-cli2.jsonc'),
    Path('.config/lint/md.markdownlint-cli2.jsonc'),
]

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to lint (defaults to config globs).',
)

LINT_CONFIG_OPTION = typer.Option(
    str(DEFAULT_CONFIG),
    '--lint-config',
    help='Config file path for markdownlint-cli2.',
)

app = typer.Typer(help='Run markdownlint-cli2 for the repo.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config: str = LINT_CONFIG_OPTION,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip markdownlint when inputs are unchanged.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run markdownlint-cli2 with repo config and caching.

    Args:
        ctx (typer.Context): Typer context.
        config (str): Config file path for markdownlint-cli2.
        cache (Optional[bool]): Toggle cache usage.
        cache_path (Optional[str]): Cache file path override.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.
        paths (List[Path]): Files or directories to lint.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(config=config, paths=paths, cache=cache, cache_path=cache_path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    legacy_configs = _find_legacy_configs(root)
    if legacy_configs:
        emit_line('Deprecated markdownlint config paths detected:', file=sys.stderr)
        for path in legacy_configs:
            rel = path.relative_to(root).as_posix()
            emit_line(f'- {rel}', file=sys.stderr)
        return 2
    config_path = normalize_path(Path(args.config), root)
    if not config_path.exists():
        emit_line(f'Config file not found: {config_path}', file=sys.stderr)
        return 2
    canonical_config = normalize_path(MARKDOWNLINT_CONFIG, root)
    try:
        is_canonical = config_path.resolve() == canonical_config.resolve()
    except OSError:
        is_canonical = config_path == canonical_config
    if not is_canonical:
        if root in config_path.parents or root == config_path:
            rel = config_path.relative_to(root).as_posix()
        else:
            rel = config_path.as_posix()
        emit_line(f'Non-canonical markdownlint config path: {rel}', file=sys.stderr)
        emit_line(
            'Use .config/lint/markdown/.markdownlint-cli2.yaml (stable; do not rename).',
            file=sys.stderr,
        )
        return 2
    if args.paths:
        md_paths = resolve_doc_paths(root, paths=args.paths, repo_root=root)
        if not md_paths:
            emit_line('No markdown files to check.')
            return 0
        cache_enabled = _resolve_cache_enabled(args.cache)
        cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
        cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
        fingerprint = _compute_fingerprint(config_path, md_paths, root)
        if cache_enabled and cache_entries is not None and fingerprint:
            cache_key = _cache_key(config_path)
            cached = cache_entries.get(cache_key, {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('Markdown lint cache hit; skipping.')
                return 0
        scoped_config = _write_scoped_config(config_path, md_paths, root)
        exit_code = _run_markdownlint(scoped_config, [], root)
        if cache_enabled and cache_entries is not None and fingerprint:
            _update_cache(cache_path, cache_entries, config_path, fingerprint)
        return exit_code
    return _run_markdownlint(config_path, [], root)


# ============================================================================
# Helpers
# ============================================================================


def _probe_command(cmd: Sequence[str]) -> bool:
    """Probe a command for a working --version call.

    Args:
        cmd (Sequence[str]): Command tokens.

    Returns:
        bool: True when the command executes successfully.

    Notes:
        Private helper for probing command availability.
    """
    try:
        result = run_command(
            [*cmd, '--version'],
            capture_output=True,
        )
    except OSError:
        return False
    return result.returncode == 0


def _wrap_cmd(exe: str) -> Sequence[str]:
    """Wrap a command for Windows shell execution when needed.

    Args:
        exe (str): Executable name.

    Returns:
        Sequence[str]: Wrapped command tokens.

    Notes:
        Private helper for Windows command wrapping.
    """
    if sys.platform.startswith('win') and exe.lower().endswith(('.cmd', '.bat')):
        return ['cmd', '/c', exe]
    return [exe]


def _select_command() -> Sequence[str]:
    """Select the markdownlint-cli2 command.

    Returns:
        Sequence[str]: Command tokens.

    Notes:
        Private helper for resolving the markdownlint executable.
    """
    cmd = resolve_npx_command(
        'markdownlint-cli2',
        exec_name='markdownlint-cli2',
        install_hint='Install it with npm or ensure npx can fetch it.',
    )
    if len(cmd) == 1:
        return _wrap_cmd(cmd[0])
    return _wrap_cmd(cmd[0]) + list(cmd[1:])


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve whether markdown lint cache is enabled.

    Args:
        value (Optional[bool]): CLI cache flag override.

    Returns:
        bool: True when cache is enabled.

    Notes:
        Private helper for cache flag resolution.
    """
    if value is not None:
        return value
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path.

    Args:
        root (Path): Repo root.
        value (Optional[str]): Cache path override.

    Returns:
        Path: Cache file path.

    Notes:
        Private helper for cache path resolution.
    """
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _find_legacy_configs(root: Path) -> List[Path]:
    """Find deprecated markdownlint config paths.

    Args:
        root (Path): Repo root.

    Returns:
        List[Path]: Legacy config paths.

    Notes:
        Private helper for deprecated path detection.
    """
    hits: List[Path] = []
    for path in LEGACY_CONFIGS:
        candidate = root / path
        if candidate.exists():
            hits.append(candidate)
    return hits


def _cache_key(config_path: Path) -> str:
    """Return cache key for the config path.

    Args:
        config_path (Path): Config path.

    Returns:
        str: Cache key string.

    Notes:
        Private helper for cache key derivation.
    """
    return config_path.resolve().as_posix()


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk.

    Args:
        path (Path): Cache file path.

    Returns:
        dict: Cache entries mapping.

    Notes:
        Private helper for cache loading.
    """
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
    """Persist cache entries to disk.

    Args:
        path (Path): Cache file path.
        entries (dict): Cache entries mapping.

    Notes:
        Private helper for cache persistence.
    """
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _normalize_fingerprint_paths(paths: List[Path], root: Path) -> List[Path]:
    """Normalize paths for fingerprinting.

    Args:
        paths (List[Path]): Paths to normalize.
        root (Path): Repo root.

    Returns:
        List[Path]: Normalized resolved paths.

    Notes:
        Private helper for fingerprint path normalization.
    """
    resolved: List[Path] = []
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        resolved.append(_safe_resolve(normalized))
    return resolved


def _safe_resolve(path: Path) -> Path:
    """Resolve paths with Windows long-path handling.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved path with long-path prefix when needed.

    Notes:
        Private helper for Windows long-path safety.
    """
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if os.name != 'nt':
        return resolved
    path_str = str(resolved)
    if path_str.startswith('\\\\?\\'):
        return resolved
    if len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if path_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_str.lstrip('\\'))
    return Path('\\\\?\\' + path_str)


def _compute_fingerprint(config_path: Path, md_paths: List[Path], root: Path) -> Optional[str]:
    """Compute a fingerprint for markdownlint inputs.

    Args:
        config_path (Path): Config file path.
        md_paths (List[Path]): Markdown paths to lint.
        root (Path): Repo root.

    Returns:
        Optional[str]: Fingerprint token or None on errors.

    Notes:
        Private helper for markdownlint cache fingerprints.
    """
    try:
        config_stat = config_path.stat()
    except OSError:
        return None
    tokens = [
        '{0}:{1}:{2}'.format(
            config_path.resolve().as_posix(), config_stat.st_mtime_ns, config_stat.st_size
        )
    ]
    for path in sorted(_normalize_fingerprint_paths(md_paths, root)):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
    config_path: Path,
    fingerprint: str,
) -> None:
    """Update the markdown lint cache.

    Args:
        cache_path (Optional[Path]): Cache file path.
        cache_entries (Optional[dict]): Cache entries mapping.
        config_path (Path): Config file path.
        fingerprint (str): Fingerprint token.

    Notes:
        Private helper for cache updates.
    """
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key(config_path)] = {
        'fingerprint': fingerprint,
    }
    _save_cache(cache_path, cache_entries)


def _run_markdownlint(config_path: Path, paths: List[Path], root: Path) -> int:
    """Run markdownlint-cli2.

    Args:
        config_path (Path): Config file path.
        paths (List[Path]): Optional explicit paths.
        root (Path): Repo root.

    Returns:
        int: Exit code.

    Notes:
        Private helper for invoking markdownlint.
    """
    cmd = list(_select_command())
    cmd.extend(['--config', str(config_path)])
    if paths:
        rel_paths = []
        for path in paths:
            normalized = path if path.is_absolute() else root / path
            rel_paths.append(normalized.relative_to(root).as_posix())
        cmd.extend(rel_paths)
    result = run_command(cmd, cwd=root)
    return result.returncode


def _normalize_scoped_paths(paths: List[Path], root: Path) -> List[str]:
    """Normalize scoped paths for the markdownlint config.

    Args:
        paths (List[Path]): Paths to normalize.
        root (Path): Repo root.

    Returns:
        List[str]: Normalized relative paths.

    Notes:
        Private helper for scoped config globs.
    """
    rel_paths: List[str] = []
    seen = set()
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        try:
            rel = normalized.resolve().relative_to(root).as_posix()
        except ValueError:
            rel = str(normalized)
        if rel in seen:
            continue
        seen.add(rel)
        rel_paths.append(rel)
    return rel_paths


def _replace_globs_section(config_text: str, globs: List[str]) -> str:  # noqa: C901
    """Replace or append the globs section in the config text.

    Args:
        config_text (str): Original config text.
        globs (List[str]): Glob patterns to insert.

    Returns:
        str: Updated config text.

    Notes:
        Private helper for scoped config updates.
    """
    lines = config_text.splitlines()
    new_lines: List[str] = []
    in_globs = False
    found = False
    for line in lines:
        stripped = line.strip()
        if not in_globs and stripped == 'globs:':
            found = True
            in_globs = True
            new_lines.append('globs:')
            for glob in globs:
                new_lines.append(f'  - "{glob}"')
            continue
        if in_globs:
            if line.startswith(' ') and stripped.startswith('-'):
                continue
            if stripped == '':
                continue
            if line == line.lstrip():
                in_globs = False
                new_lines.append(line)
            continue
        new_lines.append(line)
    if not found:
        if new_lines and new_lines[-1].strip():
            new_lines.append('')
        new_lines.append('globs:')
        for glob in globs:
            new_lines.append(f'  - "{glob}"')
    return '\n'.join(new_lines).rstrip() + '\n'


def _write_scoped_config(config_path: Path, md_paths: List[Path], root: Path) -> Path:
    """Write a scoped markdownlint config for specific paths.

    Args:
        config_path (Path): Base config path.
        md_paths (List[Path]): Markdown paths to lint.
        root (Path): Repo root.

    Returns:
        Path: Scoped config path.

    Notes:
        Private helper for scoped config output.
    """
    scoped_dir = root / 'var' / 'tmp' / 'markdownlint'
    scoped_dir.mkdir(parents=True, exist_ok=True)
    scoped_config = scoped_dir / 'scoped.markdownlint-cli2.yaml'
    config_text = read_text(config_path, encoding='utf-8')
    globs = _normalize_scoped_paths(md_paths, root)
    scoped_text = _replace_globs_section(config_text, globs)
    write_text(scoped_config, scoped_text, encoding='utf-8', newline='\n')
    return scoped_config


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI application.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
