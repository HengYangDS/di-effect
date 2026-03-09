"""Format Markdown files with mdformat."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import hashlib
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.changed import collect_changed_markdown_targets
from di_effect_tooling.docs.mdformat import override_thematic_break_renderer
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.evidence.session import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.session import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    check=False,
    include_ssot=True,
    mdformat_config=None,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)


EXCLUDE_PATTERNS = (
    '.git/**',
    '.venv/**',
    'venv/**',
    'var/**',
    'node_modules/**',
    'dist/**',
    'build/**',
    '.tox/**',
)

CACHE_ENV = 'DI_EFFECT_MDFORMAT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MDFORMAT_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/mdformat.json')
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to format (defaults to repo root).',
)

app = typer.Typer(help='Format Markdown files with mdformat.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913, C901 - CLI options surface
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    *,
    check: bool = typer.Option(
        _DEFAULTS.check,
        '--check',
        help='Check formatting without applying changes.',
    ),
    include_ssot: bool = typer.Option(
        _DEFAULTS.include_ssot,
        '--include-ssot/--exclude-ssot',
        help='Include or exclude docs/ssot Markdown files in formatting.',
    ),
    mdformat_config: Optional[str] = typer.Option(
        _DEFAULTS.mdformat_config,
        '--mdformat-config',
        help='Override mdformat config file path.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip mdformat when inputs are unchanged (check only).',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run mdformat over selected markdown files."""
    args = SimpleNamespace(
        check=check,
        include_ssot=include_ssot,
        mdformat_config=mdformat_config,
        verbose_output=verbose_output,
        cache=cache,
        cache_path=cache_path,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='markdown-format.log',
        metadata={'tool': 'run_markdown_format'},
    )

    normalized_paths = [normalize_path(path, root) for path in args.paths] if args.paths else []
    if normalized_paths:
        normalized_paths = _expand_paths(
            normalized_paths,
            root,
            include_ssot=args.include_ssot,
        )
    if not normalized_paths:
        normalized_paths = _collect_staged_markdown(root, include_ssot=args.include_ssot)
    if not normalized_paths:
        normalized_paths = _collect_repo_markdown(root, include_ssot=args.include_ssot)
    if not normalized_paths:
        emit_line('No markdown files found.')
        return 0

    exit_code = 0
    try:
        cache_enabled = args.check and _resolve_cache_enabled(value=args.cache)
        cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
        cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
        fingerprint = None
        if cache_enabled and cache_entries is not None:
            fingerprint = _compute_fingerprint(config_dir, normalized_paths, root)
            if fingerprint:
                cache_key = _cache_key(config_dir)
                cached = cache_entries.get(cache_key, {})
                if cached.get('fingerprint') == fingerprint:
                    emit_line('Markdown format cache hit; skipping.')
                    return 0
        changed = _format_markdown_files(
            normalized_paths,
            check=args.check,
            evidence=evidence,
            config_dir=config_dir,
        )
        if args.check and changed:
            exit_code = 1
        if cache_enabled and cache_entries is not None and fingerprint and not changed:
            _update_cache(cache_path, cache_entries, config_dir, fingerprint)
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'markdown_format',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _collect_staged_markdown(root: Path, *, include_ssot: bool) -> List[Path]:
    """Collect staged markdown files."""
    result = run_command(
        ['git', 'diff', '--name-only', '--cached', '--diff-filter=ACMR'],
        cwd=root,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or 'Failed to collect staged files.')

    def _include(path: Path, _rel: str) -> bool:
        return not _is_excluded(path, root, include_ssot=include_ssot)

    return collect_changed_markdown_targets(
        result.stdout.splitlines(),
        root=root,
        include_ssot=include_ssot,
        include_path=_include,
    )


def _collect_repo_markdown(root: Path, *, include_ssot: bool) -> List[Path]:
    """Collect markdown files from the repo."""
    files: List[Path] = []
    for path in resolve_doc_paths(root, paths=[root], repo_root=root):
        if _is_excluded(path, root, include_ssot=include_ssot):
            continue
        files.append(path)
    return files


def _is_excluded(path: Path, root: Path, *, include_ssot: bool) -> bool:
    """Return True when a path should be excluded from formatting."""
    rel = path.relative_to(root).as_posix()
    if not include_ssot and rel.startswith('docs/ssot/'):
        return True
    return any(fnmatch.fnmatch(rel, pattern) for pattern in EXCLUDE_PATTERNS)


def _expand_paths(paths: List[Path], root: Path, *, include_ssot: bool) -> List[Path]:
    """Resolve CLI paths into markdown file paths."""
    expanded: List[Path] = []
    for path in resolve_doc_paths(root, paths=paths, repo_root=root):
        if _is_excluded(path, root, include_ssot=include_ssot):
            continue
        expanded.append(path)
    return expanded


def _resolve_cache_enabled(*, value: Optional[bool]) -> bool:
    """Resolve cache enablement from CLI/env defaults."""
    return resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path from CLI/env defaults."""
    return resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _resolve_config_path(config_dir: Optional[Path]) -> Optional[Path]:
    """Return the mdformat config file path if present."""
    if config_dir is None:
        return None
    for name in ('mdformat.toml', '.mdformat.toml'):
        config_path = config_dir / name
        if config_path.exists():
            return config_path
    return config_dir


def _cache_key(config_dir: Optional[Path]) -> str:
    """Return the cache key for a given config path."""
    config_path = _resolve_config_path(config_dir)
    if config_path is None:
        return 'default'
    return config_path.resolve().as_posix()


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _normalize_fingerprint_paths(paths: List[Path], root: Path) -> List[Path]:
    """Normalize and resolve paths for fingerprinting."""
    resolved: List[Path] = []
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        resolved.append(_safe_resolve(normalized))
    return resolved


def _safe_resolve(path: Path) -> Path:
    """Resolve paths, handling Windows long-path prefixes when needed."""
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


def _script_token() -> Optional[str]:
    """Return a fingerprint token for this script."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _compute_fingerprint(
    config_dir: Optional[Path],
    paths: List[Path],
    root: Path,
) -> Optional[str]:
    """Compute a cache fingerprint for inputs and config."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    script_token = _script_token()
    if script_token:
        tokens.append('script:{0}'.format(script_token))
    config_path = _resolve_config_path(config_dir)
    if config_path is None:
        tokens.append('config:none')
    else:
        try:
            config_stat = config_path.stat()
        except OSError:
            return None
        tokens.append(
            'config:{0}:{1}:{2}'.format(
                config_path.resolve().as_posix(), config_stat.st_mtime_ns, config_stat.st_size
            )
        )
    for path in sorted(_normalize_fingerprint_paths(paths, root)):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
    config_dir: Optional[Path],
    fingerprint: str,
) -> None:
    """Update the cache fingerprint for the current config."""
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key(config_dir)] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _resolve_extensions(opts: dict) -> List[str]:
    """Resolve mdformat parser extensions."""
    import mdformat.plugins

    if opts.get('extensions') is None:
        return list(mdformat.plugins.PARSER_EXTENSIONS)
    return list(opts['extensions'])


def _resolve_codeformatters(opts: dict) -> List[str]:
    """Resolve mdformat code formatter plugins."""
    import mdformat.plugins

    if opts.get('codeformatters') is None:
        return list(mdformat.plugins.CODEFORMATTERS)
    return list(opts['codeformatters'])


def _protect_math_blocks(markdown: str) -> Tuple[str, List[str]]:
    """Protect $$...$$ math blocks from mdformat escaping."""
    blocks: List[str] = []

    def _replace(match: Match[str]) -> str:
        idx = len(blocks)
        blocks.append(match.group(0))
        return '@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx)

    protected = re.sub(r'\$\$.*?\$\$', _replace, markdown, flags=re.DOTALL)
    return protected, blocks


def _restore_math_blocks(markdown: str, blocks: List[str]) -> str:
    """Restore protected $$...$$ math blocks after mdformat."""
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace('@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx), block)
    return restored


def _format_markdown_files(
    paths: List[Path],
    *,
    check: bool,
    evidence: EvidenceSession,
    config_dir: Optional[Path],
) -> List[Path]:
    """Format markdown files in place or report unformatted files."""
    from mdformat import _api as mdformat_api
    from mdformat._conf import DEFAULT_OPTS
    from mdformat._conf import InvalidConfError
    from mdformat._conf import read_toml_opts
    from mdformat._util import detect_newline_type

    override_thematic_break_renderer()

    changed: List[Path] = []
    for path in paths:
        safe_path = _safe_resolve(path)
        opts_source = config_dir or path.parent
        try:
            toml_opts, _ = read_toml_opts(opts_source)
        except InvalidConfError as exc:
            raise RuntimeError(str(exc)) from exc
        opts = {**DEFAULT_OPTS, **toml_opts}
        extensions = _resolve_extensions(opts)
        codeformatters = _resolve_codeformatters(opts)

        original_md = safe_path.read_bytes().decode()
        protected_md, protected_math_blocks = _protect_math_blocks(original_md)
        formatted_md = mdformat_api.text(
            protected_md,
            options=opts,
            extensions=extensions,
            codeformatters=codeformatters,
            _filename=str(path),
        )
        formatted_md = _restore_math_blocks(formatted_md, protected_math_blocks)
        newline = detect_newline_type(original_md, opts['end_of_line'])
        formatted_md = formatted_md.replace('\n', newline)
        if formatted_md != original_md:
            changed.append(path)
            if not check:
                safe_path.write_bytes(formatted_md.encode())

    if changed and check:
        for path in changed:
            evidence.emit(f'File "{path}" is not formatted.')

    return changed


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
