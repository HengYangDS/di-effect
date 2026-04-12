"""Check CLI scripts for config option wiring."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.inventory import iter_cli_scripts
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_CACHE_ENABLE_ENV
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_CACHE_PATH_ENV
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_CACHE_VERSION
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_DEFAULT_CACHE_PATH
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_DOC_PATH
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_ENTRYPOINT_TOKENS
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_REQUIRED_TOKENS
from di_effect_tooling.repo.cli_config_policy import CLI_CONFIG_SCRIPT_PATH_TOKEN
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


REQUIRED_TOKENS = CLI_CONFIG_REQUIRED_TOKENS
ENTRYPOINT_TOKENS = CLI_CONFIG_ENTRYPOINT_TOKENS
SCRIPT_PATH_TOKEN = CLI_CONFIG_SCRIPT_PATH_TOKEN
DOC_PATH = Path(CLI_CONFIG_DOC_PATH)
CACHE_ENV = CLI_CONFIG_CACHE_ENABLE_ENV
CACHE_PATH_ENV = CLI_CONFIG_CACHE_PATH_ENV
CACHE_VERSION = CLI_CONFIG_CACHE_VERSION
DEFAULT_CACHE_PATH = Path(CLI_CONFIG_DEFAULT_CACHE_PATH)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check CLI config option wiring.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the CLI config wiring check."""
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run()


# ============================================================================
# Helpers
# ============================================================================


def _missing_tokens(text: str) -> List[str]:
    """Return missing tokens."""
    missing = [token for token in REQUIRED_TOKENS if token not in text]
    if not any(token in text for token in ENTRYPOINT_TOKENS):
        missing.append('one of: {0}'.format(', '.join(ENTRYPOINT_TOKENS)))
    if SCRIPT_PATH_TOKEN not in text:
        missing.append(SCRIPT_PATH_TOKEN)
    return missing


def _resolve_cache_enabled() -> bool:
    """Return True when cache is enabled via env."""
    return resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache path from env or default."""
    return resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'cli_config'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path, expected_version=CACHE_VERSION)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append stat tokens for paths, returning success."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(root: Path) -> Optional[str]:
    """Compute a cache fingerprint for inputs and docs."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    if not _append_stat_tokens(tokens, [Path(__file__).resolve()]):
        return None
    doc_path = root / DOC_PATH
    if doc_path.exists() and not _append_stat_tokens(tokens, [doc_path.resolve()]):
        return None
    sources = [path.resolve() for path in iter_cli_scripts(root)]
    if sources and not _append_stat_tokens(tokens, sorted(sources)):
        return None
    if not sources:
        tokens.append('sources:none')
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _resolve_cache_state(root: Path) -> Tuple[Optional[Path], Optional[dict]]:
    """Resolve cache path and entries when caching is enabled."""
    if not _resolve_cache_enabled():
        return None, None
    cache_path = _resolve_cache_path(root)
    if not cache_path:
        return None, None
    return cache_path, _load_cache(cache_path)


def _resolve_cache_fingerprint(
    root: Path, cache_entries: Optional[dict]
) -> Tuple[Optional[str], bool]:
    """Return (fingerprint, cache_hit) for current inputs."""
    if cache_entries is None:
        return None, False
    fingerprint = _compute_fingerprint(root)
    if not fingerprint:
        return None, False
    cached = cache_entries.get(_cache_key(), {})
    return fingerprint, cached.get('fingerprint') == fingerprint


def _collect_failures(root: Path) -> List[str]:
    """Collect CLI config wiring failures."""
    failures: List[str] = []
    doc_path = root / DOC_PATH
    if not doc_path.exists():
        failures.append('Missing CLI config doc: {0}'.format(DOC_PATH.as_posix()))
    for path in iter_cli_scripts(root):
        try:
            text = read_text(path, encoding='utf-8')
        except OSError:
            continue
        missing = _missing_tokens(text)
        if missing:
            rel = path.relative_to(root).as_posix()
            failures.append('{0} missing: {1}'.format(rel, ', '.join(missing)))
    return failures


def _run() -> int:
    """Execute the CLI config wiring check."""
    root = repo_root()
    cache_path, cache_entries = _resolve_cache_state(root)
    fingerprint, cache_hit = _resolve_cache_fingerprint(root, cache_entries)
    if cache_hit:
        emit_check_skip('CLI config wiring', reason='cache hit')
        return 0

    failures = _collect_failures(root)
    if failures:
        emit_check_failure_report(
            'CLI config wiring',
            rows=[('Documentation', DOC_PATH.as_posix())],
            issues=failures,
            hint=(
                'wire CONFIG_OPTION, CONFIG_SECTION_OPTION, LOG_JSON_OPTION, and '
                'prepare_cli_args(..., script_path=Path(__file__)) in governed CLI scripts'
            ),
        )
        return 1
    if cache_entries is not None and cache_path is not None and fingerprint:
        cache_entries[_cache_key()] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    emit_check_success('CLI config wiring')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
