"""Validate Markdown math formulas for common escaping/rendering issues."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import re
from pathlib import Path
from types import SimpleNamespace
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
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CACHE_ENV = 'DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/markdown_math_formulas.json')

FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
DOUBLE_ESCAPED_COMMAND_RE = re.compile(r'(?<!\\)\\\\[A-Za-z]')
ESCAPED_UNDERSCORE_RE = re.compile(r'(?<!\\)\\_')
DOUBLE_ESCAPED_UNDERSCORE_RE = re.compile(r'(?<!\\)\\\\_')
PLACEHOLDER_TOKEN = '@@DI_EFFECT_MATH_BLOCK_'
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(
    help='Validate Markdown math formulas for common escaping/rendering issues.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip markdown math checks when inputs are unchanged.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the markdown math formula checker."""
    args = SimpleNamespace(paths=paths, cache=cache, cache_path=cache_path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    issues: List[str] = []

    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_check_skip('Markdown math formula', reason='no markdown files to check')
        return 0

    cache_enabled = _resolve_cache_enabled(args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(candidates, root)
        cached = cache_entries.get(_cache_key(), {}) if fingerprint else {}
        if cached.get('fingerprint') == fingerprint:
            emit_check_skip('Markdown math formula', reason='cache hit')
            return 0

    for path in candidates:
        rel_path = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        issues.extend(_scan_math_issues(text, rel_path))

    if issues:
        emit_check_failure_report(
            'Markdown math formulas',
            issues=issues,
            hint='fix malformed $$ blocks and remove formatter-induced escape sequences such as \\\\frac or \\_',
        )
        return 1

    if cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_check_success('Markdown math formulas')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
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


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'markdown_math_formulas'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _normalize_fingerprint_paths(paths: List[Path], root: Path) -> List[Path]:
    """Normalize and resolve candidate paths for fingerprinting."""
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


def _compute_fingerprint(paths: List[Path], root: Path) -> Optional[str]:
    """Compute a cache fingerprint for inputs and this script."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    script_token = _script_token()
    if script_token:
        tokens.append('script:{0}'.format(script_token))
    for path in sorted(_normalize_fingerprint_paths(paths, root)):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path], cache_entries: Optional[dict], fingerprint: str
) -> None:
    """Update cache entries with the latest fingerprint."""
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _scan_math_issues(text: str, rel_path: str) -> List[str]:
    """Scan a markdown document for formula-level issues."""
    issues: List[str] = []
    if PLACEHOLDER_TOKEN in text:
        issues.append(
            '{0} contains unresolved mdformat math placeholder token {1}.'.format(
                rel_path, PLACEHOLDER_TOKEN
            )
        )

    lines = text.splitlines()
    fence: Optional[str] = None
    fence_len = 0
    in_block = False
    block_start_line = 0
    block_lines: List[str] = []

    for line_no, line in enumerate(lines, 1):
        stripped = line.rstrip('\n')
        fence, fence_len, is_fence = _update_fence_state(stripped, fence, fence_len)
        if is_fence:
            continue
        if fence is not None:
            continue

        if stripped.strip() == '$$':
            if in_block:
                issues.extend(
                    _validate_formula(
                        '\n'.join(block_lines),
                        rel_path=rel_path,
                        line_no=block_start_line,
                    )
                )
                in_block = False
                block_start_line = 0
                block_lines = []
            else:
                in_block = True
                block_start_line = line_no
                block_lines = []
            continue

        if in_block:
            block_lines.append(stripped)
            continue

        issues.extend(_scan_inline_display_math(stripped, rel_path=rel_path, line_no=line_no))

    if in_block:
        issues.append(f'{rel_path}:{block_start_line} has opening $$ without matching closing $$.')

    return issues


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    """Update markdown fence state."""
    match = FENCE_RE.match(line)
    if not match:
        return fence, fence_len, False
    fence_chars = match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _scan_inline_display_math(line: str, *, rel_path: str, line_no: int) -> List[str]:
    """Scan inline occurrences of $$...$$ on a single line."""
    issues: List[str] = []
    cursor = 0
    while True:
        start = line.find('$$', cursor)
        if start < 0:
            return issues
        end = line.find('$$', start + 2)
        if end < 0:
            issues.append(f'{rel_path}:{line_no} has unmatched $$ delimiter.')
            return issues
        formula = line[start + 2 : end]
        issues.extend(_validate_formula(formula, rel_path=rel_path, line_no=line_no))
        cursor = end + 2


def _validate_formula(formula: str, *, rel_path: str, line_no: int) -> List[str]:
    """Validate one formula body and return issues."""
    issues: List[str] = []

    if PLACEHOLDER_TOKEN in formula:
        issues.append(f'{rel_path}:{line_no} contains unresolved mdformat math placeholder token.')
    if ESCAPED_UNDERSCORE_RE.search(formula):
        issues.append(f'{rel_path}:{line_no} contains \\_ in math block; use _ for subscripts.')
    if DOUBLE_ESCAPED_COMMAND_RE.search(formula):
        issues.append(
            f'{rel_path}:{line_no} contains \\\\<letter> in math block; remove double escaping.'
        )
    if DOUBLE_ESCAPED_UNDERSCORE_RE.search(formula):
        issues.append(
            f'{rel_path}:{line_no} contains \\\\_ in math block; remove double-escaped underscore.'
        )

    brace_balance = _brace_balance(formula)
    if brace_balance < 0:
        issues.append(f'{rel_path}:{line_no} has unmatched closing brace in math block.')
    elif brace_balance > 0:
        issues.append(f'{rel_path}:{line_no} has unmatched opening brace in math block.')
    return issues


def _brace_balance(formula: str) -> int:
    """Return brace balance: negative if early close, positive if remaining opens."""
    depth = 0
    escaped = False
    for ch in formula:
        if escaped:
            escaped = False
            continue
        if ch == '\\':
            escaped = True
            continue
        if ch == '{':
            depth += 1
            continue
        if ch == '}':
            depth -= 1
            if depth < 0:
                return -1
    return depth


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
