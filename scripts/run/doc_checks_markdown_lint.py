"""Markdown lint helpers and a cache-aware scoped runner for doc checks."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import hashlib
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_CACHE_ENABLE_ENV
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_CACHE_PATH_ENV
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_CACHE_VERSION
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_DEFAULT_CACHE_PATH
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_NPX_PACKAGE
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

DEFAULT_CACHE_PATH = Path(MARKDOWN_LINT_DEFAULT_CACHE_PATH)
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def _build_markdownlint_command(rel_all: Sequence[str]) -> List[str]:
    """Build the markdownlint command with fast explicit-path execution."""
    if rel_all:
        return build_module_command(
            'scripts.run.doc_checks_markdown_lint',
            '--cache',
            *_filter_ignored_paths(rel_all),
        )
    return build_module_command('scripts.checks.check_markdown_lint')


# ============================================================================
# Helpers
# ============================================================================


def _parse_args(
    argv: Optional[Sequence[str]] = None,
) -> Tuple[Optional[bool], Optional[str], List[str], int]:
    """Parse a small CLI surface for scoped markdownlint runs."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    cache_enabled: Optional[bool] = None
    cache_path: Optional[str] = None
    paths: List[str] = []
    index = 0
    while index < len(tokens):
        token = str(tokens[index]).strip()
        if token in {'-h', '--help'}:
            emit_check_usage(
                'Markdown lint',
                usage=(
                    'python -m scripts.run.doc_checks_markdown_lint '
                    '[--cache|--no-cache] [--cache-path PATH] [PATH ...]'
                ),
                description='Run scoped markdownlint with cache-aware skips.',
            )
            return None, None, [], 0
        if token == '--cache':
            cache_enabled = True
            index += 1
            continue
        if token == '--no-cache':
            cache_enabled = False
            index += 1
            continue
        if token == '--cache-path':
            index += 1
            if index >= len(tokens):
                emit_check_error('Markdown lint', reason='missing value for --cache-path')
                return None, None, [], 2
            cache_path = str(tokens[index]).strip()
            index += 1
            continue
        if token.startswith('-'):
            emit_check_error('Markdown lint', reason='unsupported option: {0}'.format(token))
            return None, None, [], 2
        paths.append(token)
        index += 1
    return cache_enabled, cache_path, paths, 0


def _run_scoped_markdownlint(
    scoped_paths: Sequence[str],
    *,
    cache: Optional[bool],
    cache_path: Optional[str],
) -> int:
    """Run direct markdownlint for one scoped markdown path list."""
    root = repo_root()
    config_path = Path(MARKDOWNLINT_CONFIG)
    cache_enabled = resolve_cache_enabled(
        value=cache,
        env_name=MARKDOWN_LINT_CACHE_ENABLE_ENV,
        default=False,
    )
    resolved_cache_path = (
        resolve_cache_path(
            root=root,
            value=cache_path,
            env_name=MARKDOWN_LINT_CACHE_PATH_ENV,
            default_path=DEFAULT_CACHE_PATH,
        )
        if cache_enabled
        else None
    )
    cache_entries = (
        load_cache_entries(resolved_cache_path, expected_version=MARKDOWN_LINT_CACHE_VERSION)
        if cache_enabled and resolved_cache_path is not None
        else None
    )
    fingerprint = _compute_fingerprint(config_path, scoped_paths, root)
    if cache_enabled and cache_entries is not None and fingerprint:
        cached = cache_entries.get(_cache_key(config_path), {})
        if isinstance(cached, dict) and cached.get('fingerprint') == fingerprint:
            emit_check_skip('Markdown lint', reason='cache hit')
            return 0
    result = run_command(_build_direct_markdownlint_command(scoped_paths), cwd=root)
    if result.returncode == 0 and cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(resolved_cache_path, cache_entries, config_path, fingerprint)
    return result.returncode


def _build_direct_markdownlint_command(paths: Sequence[str]) -> List[str]:
    """Build the direct markdownlint-cli2 command for scoped paths."""
    command = resolve_npx_command(
        MARKDOWN_LINT_NPX_PACKAGE,
        exec_name='markdownlint-cli2',
        install_hint=(
            'Install markdownlint-cli2 globally or ensure npx can fetch '
            f'{MARKDOWN_LINT_NPX_PACKAGE}.'
        ),
    )
    return [
        *_wrap_shell_command(command),
        '--config',
        str(MARKDOWNLINT_CONFIG),
        '--no-globs',
        *_markdownlint_literal_paths(paths),
    ]


def _cache_key(config_path: Path) -> str:
    """Return cache key for the config path."""
    return config_path.resolve().as_posix()


def _normalize_fingerprint_paths(paths: Sequence[str], root: Path) -> List[Path]:
    """Normalize scoped paths for fingerprinting."""
    resolved: List[Path] = []
    for raw in paths:
        normalized = Path(raw)
        if not normalized.is_absolute():
            normalized = root / normalized
        resolved.append(_safe_resolve(normalized))
    return resolved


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
    config_path: Path, scoped_paths: Sequence[str], root: Path
) -> Optional[str]:
    """Return a fingerprint for one scoped markdownlint invocation."""
    try:
        config_stat = config_path.stat()
    except OSError:
        return None
    tokens = [
        '{0}:{1}:{2}'.format(
            config_path.resolve().as_posix(),
            config_stat.st_mtime_ns,
            config_stat.st_size,
        )
    ]
    for path in sorted(_normalize_fingerprint_paths(scoped_paths, root)):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path],
    cache_entries: dict,
    config_path: Path,
    fingerprint: str,
) -> None:
    """Persist one successful scoped markdownlint fingerprint."""
    if cache_path is None:
        return
    cache_entries[_cache_key(config_path)] = {'fingerprint': fingerprint}
    save_cache_entries(
        path=cache_path,
        entries=cache_entries,
        version=MARKDOWN_LINT_CACHE_VERSION,
    )


def _markdownlint_literal_paths(paths: Sequence[str]) -> List[str]:
    """Return literal markdownlint path arguments for a scoped markdown list."""
    return [':' + str(path).replace('\\', '/').strip() for path in paths]


def _filter_ignored_paths(paths: Sequence[str]) -> List[str]:
    """Filter scoped markdown targets against markdownlint ignore rules."""
    ignore_patterns = _markdownlint_ignore_patterns()
    return [path for path in paths if not _is_ignored_path(path, ignore_patterns)]


@lru_cache(maxsize=1)
def _markdownlint_ignore_patterns() -> Tuple[str, ...]:
    """Return ignore glob patterns from the canonical markdownlint config."""
    patterns: List[str] = []
    in_ignores = False
    for raw_line in read_text(MARKDOWNLINT_CONFIG, encoding='utf-8').splitlines():
        stripped = raw_line.strip()
        if not in_ignores:
            in_ignores = stripped == 'ignores:'
            continue
        if not stripped:
            continue
        if not stripped.startswith('- '):
            break
        patterns.append(stripped[2:].strip().strip('\'"'))
    return tuple(patterns)


def _is_ignored_path(path: str, ignore_patterns: Sequence[str]) -> bool:
    """Return whether one scoped markdown path is ignored by markdownlint config."""
    normalized = str(path).replace('\\', '/').strip().lstrip(':')
    return any(fnmatch.fnmatchcase(normalized, pattern) for pattern in ignore_patterns)


def _wrap_shell_command(parts: Sequence[str]) -> List[str]:
    """Wrap Windows batch launchers for direct subprocess execution."""
    command = list(parts)
    if command and sys.platform.startswith('win') and command[0].lower().endswith(('.cmd', '.bat')):
        return ['cmd', '/c', *command]
    return command


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run scoped markdownlint with direct execution and cache-aware skips."""
    cache_enabled, cache_path, scoped_paths, exit_code = _parse_args(argv)
    if exit_code != 0:
        return exit_code
    if not scoped_paths:
        emit_check_skip('Markdown lint', reason='no markdown files to check')
        return 0
    return _run_scoped_markdownlint(
        scoped_paths,
        cache=cache_enabled,
        cache_path=cache_path,
    )


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
