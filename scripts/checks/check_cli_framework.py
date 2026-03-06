"""Ensure CLI modules use framework CLI adapters instead of direct parser imports."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.cli_framework_policy import CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES
from di_effect_tooling.repo.cli_framework_policy import CLI_FRAMEWORK_DEFAULT_PATHS
from di_effect_tooling.repo.cli_framework_policy import CLI_FRAMEWORK_EXCLUDED_DIRS
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ARGPARSE_RE = re.compile(r'^\s*(import argparse|from argparse import)\b')
CLICK_IMPORT_RE = re.compile(r'^\s*(import click|from click import)\b')
TYPER_IMPORT_RE = re.compile(r'^\s*(import typer|from typer import|from typer\.main import)\b')
DEFAULT_PATHS = CLI_FRAMEWORK_DEFAULT_PATHS
EXCLUDED_DIRS = CLI_FRAMEWORK_EXCLUDED_DIRS
CACHE_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_FRAMEWORK_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/cli_framework.json')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Ensure CLI modules avoid argparse and direct click/typer imports.',
    add_completion=False,
)

ROOT_OPT = typer.Option(None, '--root', help='Repo root to scan (default: auto-detect).')

PATHS_OPT = typer.Option(
    None,
    '--path',
    help=f'Paths to scan (defaults to {", ".join(DEFAULT_PATHS)}).',
)


@app.command()
def run(
    ctx: typer.Context,
    root: Optional[str] = ROOT_OPT,
    paths: Optional[List[str]] = PATHS_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the CLI framework check."""
    args = SimpleNamespace(root=root, paths=paths)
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


def _walk_paths(root: Path, pathspecs: Sequence[str]) -> Iterable[Path]:
    """Return walk paths."""
    for spec in pathspecs:
        start = root / spec
        if not start.exists():
            continue
        for path in iter_paths_by_glob(start, ['*.py'], skip_parts=EXCLUDED_DIRS):
            yield path


def _collect_candidates(root: Path, pathspecs: Sequence[str]) -> List[Path]:
    """Return collect candidates."""
    files = git_ls_files(root, pathspecs)
    if files:
        return files
    return list(_walk_paths(root, pathspecs))


def _path_matches_prefix(rel_path: str, prefix: str) -> bool:
    """Return whether rel_path is inside prefix."""
    return rel_path == prefix or rel_path.startswith(prefix + '/')


def _scan_files(root: Path, files: Iterable[Path]) -> List[Tuple[str, int, str]]:
    """Return scan files."""
    violations: List[Tuple[str, int, str]] = []
    for path in files:
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            rel_path = str(path)
        try:
            content = read_text(path, encoding='utf-8-sig')
        except (OSError, UnicodeError):
            continue
        adapter_enforced = any(
            _path_matches_prefix(rel_path, prefix)
            for prefix in CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES
        )
        for idx, line in enumerate(content.splitlines(), start=1):
            if ARGPARSE_RE.match(line):
                violations.append((rel_path, idx, line.strip()))
            if adapter_enforced and CLICK_IMPORT_RE.match(line):
                violations.append((rel_path, idx, 'direct click import: ' + line.strip()))
            if adapter_enforced and TYPER_IMPORT_RE.match(line):
                violations.append((rel_path, idx, 'direct typer import: ' + line.strip()))
    return violations


def _resolve_cache_enabled() -> bool:
    """Return True when cache is enabled via env."""
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache path from env or default."""
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'cli_framework'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if payload.get('version') != CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append stat tokens for paths, returning success."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(candidates: List[Path]) -> Optional[str]:
    """Compute a cache fingerprint for candidate files."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    if not _append_stat_tokens(tokens, [Path(__file__).resolve()]):
        return None
    if candidates and not _append_stat_tokens(
        tokens, sorted(path.resolve() for path in candidates)
    ):
        return None
    if not candidates:
        tokens.append('sources:none')
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _run(args) -> int:
    """Run."""
    root = repo_root() if args.root is None else Path(args.root).resolve()
    pathspecs = tuple(args.paths) if args.paths else DEFAULT_PATHS
    candidates = _collect_candidates(root, pathspecs)
    cache_enabled = _resolve_cache_enabled()
    cache_path = _resolve_cache_path(root) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_entries is not None:
        fingerprint = _compute_fingerprint(candidates)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('CLI framework cache hit; skipping.')
                return 0
    violations = _scan_files(root, candidates)
    if violations:
        emit_line('CLI framework import violations found:')
        for rel_path, lineno, line in violations:
            emit_line(f'- {rel_path}:{lineno}: {line}')
        return 1
    if cache_entries is not None and cache_path is not None and fingerprint:
        cache_entries[_cache_key()] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    emit_line('CLI framework check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
