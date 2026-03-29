"""Validate common Markdown formatting pitfalls.

Validates:
- H1 placement and heading spacing
- Code fence integrity and language identifiers
- Common repository-specific title rules
"""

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
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_ALLOWED_FENCE_LANGS
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_BASH_PROMPT_PREFIXES
from di_effect_tooling.repo.doc_format_policy import DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CACHE_ENV = 'DI_EFFECT_MARKDOWN_FORMAT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_FORMAT_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/markdown_format.json')


FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
ADR_FILE_RE = re.compile(r'^ADR-(\d{3})-')
ADR_SECTION_RE = re.compile(r'^\d{2}_[A-Z0-9].*\.md$')
SERIES_RE = re.compile(r'^\d{2}$')
CORE_PARTS_MIN = 5
ADR_SECTION_PARTS_MIN = 4
PACKAGE_README_PARTS = 3
MAX_HEADING_LEVEL = 6
_WINDOWS_LONG_PATH_THRESHOLD = 248
MYST_DIRECTIVE_FENCE_RE = re.compile(r'^\{[a-z0-9_-]+\}$')
BASH_PROMPT_PREFIXES = DOC_FORMAT_BASH_PROMPT_PREFIXES
POWERSHELL_PROMPT_PREFIXES = DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(help='Validate common Markdown formatting pitfalls.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    *,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip markdown format checks when inputs are unchanged.',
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
    """Run the markdown format check."""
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
    errors = []

    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_check_skip('Markdown format', reason='no markdown files to check')
        return 0

    cache_enabled = _resolve_cache_enabled(value=args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(candidates, root)
        cached = cache_entries.get(_cache_key(), {}) if fingerprint else {}
        if cached.get('fingerprint') == fingerprint:
            emit_check_skip('Markdown format', reason='cache hit')
            return 0

    for path in candidates:
        rel_path = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        lines = text.splitlines()
        errors.extend(_check_h1(lines, rel_path))
        errors.extend(_check_code_blocks(lines, rel_path))
        errors.extend(_scan_fences_and_headings(lines, rel_path))

    if errors:
        emit_check_failure_report(
            'Markdown format',
            issues=errors,
            hint='keep H1/title rules, use lowercase fenced code-block languages, and avoid prompt or blank-edge fences',
        )
        return 1

    if cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_check_success('Markdown format')
    return 0


# ============================================================================
# Helpers
# ============================================================================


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


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'markdown_format'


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


def _first_non_empty(lines: list, start: int = 0) -> tuple:
    """Return the index and content of the first non-empty line."""
    for idx in range(start, len(lines)):
        if lines[idx].strip():
            return idx, lines[idx]
    return None, None


def _display_rel_path(rel_path: Path) -> str:
    """Return one repo-relative path using POSIX separators for human output."""
    return rel_path.as_posix()


def _is_front_matter(line: str) -> bool:
    """Return True when the line starts front matter."""
    return line.strip() == '---'


def _find_front_matter_end(lines: list, start: int) -> int:
    """Return the index of the front-matter end marker."""
    for idx in range(start, len(lines)):
        if lines[idx].strip() == '---':
            return idx
    return -1


def _check_ssot_title(rel_path: Path, title: str) -> list:
    """Return check ssot title."""
    display_rel_path = _display_rel_path(rel_path)
    if (
        rel_path.parts[:2] == ('docs', 'ssot')
        and title
        and not (title[0].isupper() or title[0].isdigit())
    ):
        return [f'{display_rel_path}: H1 title must start with uppercase letter or digit']
    return []


def _check_ssot_special_files(rel_path: Path, title: str) -> list:
    """Return check ssot special files."""
    display_rel_path = _display_rel_path(rel_path)
    if rel_path == Path('docs/README.md') and not title.startswith('DI+Effect'):
        return [f"{display_rel_path}: H1 title must start with 'DI+Effect'"]
    if rel_path == Path('docs/operations/registry-guide.md') and not title.startswith('REGISTRY'):
        return [f"{display_rel_path}: H1 title must start with 'REGISTRY'"]
    if rel_path == Path('docs/operations/notice.md') and not title.startswith('SSOT'):
        return [f"{display_rel_path}: H1 title must start with 'SSOT'"]
    return []


def _check_adr_title(rel_path: Path, title: str) -> list:
    """Return check adr title."""
    display_rel_path = _display_rel_path(rel_path)
    errors: list = []
    if rel_path.parts[:3] != ('docs', 'ssot', 'adr') or _is_adr_section_file(rel_path):
        return errors
    adr_match = ADR_FILE_RE.match(rel_path.name)
    if adr_match:
        expected = f'ADR-{adr_match.group(1)}'
        if not title.startswith(expected):
            errors.append(f"{display_rel_path}: H1 title must start with '{expected}'")
        return errors
    if rel_path.name == 'README.md':
        if not title.startswith(('Architecture Decision Records', 'ADR')):
            errors.append(
                f"{display_rel_path}: H1 title must start with 'Architecture Decision Records' or 'ADR'"
            )
        return errors
    if not title.startswith('ADR'):
        errors.append(f"{display_rel_path}: H1 title must start with 'ADR'")
    return errors


def _is_adr_section_file(rel_path: Path) -> bool:
    """Return whether a file is a section under an ADR directory."""
    if rel_path.parts[:3] != ('docs', 'ssot', 'adr'):
        return False
    if len(rel_path.parts) < ADR_SECTION_PARTS_MIN:
        return False
    parent = rel_path.parts[3]
    if parent.startswith(('ADR-', 'ADR_')):
        return bool(ADR_SECTION_RE.match(rel_path.name))
    if parent == 'reports' and len(rel_path.parts) >= ADR_SECTION_PARTS_MIN + 1:
        report_parent = rel_path.parts[4]
        if report_parent.startswith(('ADR-', 'ADR_')):
            return bool(ADR_SECTION_RE.match(rel_path.name))
    return False


def _check_core_series_title(rel_path: Path, title: str) -> list:
    """Return check core series title."""
    display_rel_path = _display_rel_path(rel_path)
    parts = rel_path.parts
    if parts[:3] == ('docs', 'ssot', 'core') and len(parts) >= CORE_PARTS_MIN:
        series = parts[3]
        if (
            SERIES_RE.match(series)
            and rel_path.name not in {'README.md', '00_STATUS.md'}
            and not title.startswith(series)
        ):
            return [f"{display_rel_path}: H1 title must start with '{series}'"]
    return []


def _check_root_readme(rel_path: Path, title: str) -> list:
    """Return check root readme."""
    display_rel_path = _display_rel_path(rel_path)
    if rel_path == Path('README.md') and not title.startswith('di-effect'):
        return [f"{display_rel_path}: H1 title must start with 'di-effect'"]
    return []


def _check_package_readme(rel_path: Path, title: str) -> list:
    """Return check package readme."""
    display_rel_path = _display_rel_path(rel_path)
    parts = rel_path.parts
    if (
        len(parts) == PACKAGE_README_PARTS
        and parts[0] == PACKAGES_DIRNAME
        and parts[2] == 'README.md'
    ):
        expected = parts[1]
        if not title.startswith(expected):
            return [f"{display_rel_path}: H1 title must start with '{expected}'"]
    return []


def _check_heading_prefix(rel_path: Path, title: str) -> list:
    """Check heading prefixes against naming rules."""
    errors = []
    errors.extend(_check_ssot_title(rel_path, title))
    errors.extend(_check_ssot_special_files(rel_path, title))
    errors.extend(_check_adr_title(rel_path, title))
    errors.extend(_check_core_series_title(rel_path, title))
    errors.extend(_check_root_readme(rel_path, title))
    errors.extend(_check_package_readme(rel_path, title))
    return errors


def _front_matter_start(lines: list) -> tuple:
    """Return front-matter start position and first content line."""
    first_idx, first_line = _first_non_empty(lines)
    if first_line is None:
        return None, None, []
    if _is_front_matter(first_line):
        end_idx = _find_front_matter_end(lines, first_idx + 1)
        if end_idx == -1:
            return first_idx, None, [f'{first_idx + 1} front matter not closed']
        first_idx, first_line = _first_non_empty(lines, end_idx + 1)
    return first_idx, first_line, []


def _check_h1(lines: list, rel_path: Path) -> list:
    """Return check h1."""
    display_rel_path = _display_rel_path(rel_path)
    first_idx, first_line, errors = _front_matter_start(lines)
    if first_line is None:
        return errors
    if not first_line.startswith('# '):
        errors.append(f'{display_rel_path}:{first_idx + 1} missing H1 heading at document start')
        return errors
    title = first_line[2:].strip()
    errors.extend(_check_heading_prefix(rel_path, title))
    return errors


def _heading_space_error(rel_path: Path, line_no: int, stripped: str) -> Optional[str]:
    """Return heading space error."""
    display_rel_path = _display_rel_path(rel_path)
    if not stripped.startswith('#'):
        return None
    count = 0
    for ch in stripped:
        if ch == '#':
            count += 1
        else:
            break
    if 1 <= count <= MAX_HEADING_LEVEL:
        tail = stripped[count:]
        if tail and not tail.startswith(' '):
            return f'{display_rel_path}:{line_no} heading missing space after #'
    return None


def _is_allowed_fence_lang(token: str) -> bool:
    """Return whether one fence token is allowed by repo policy."""
    if token in DOC_FORMAT_ALLOWED_FENCE_LANGS:
        return True
    return bool(MYST_DIRECTIVE_FENCE_RE.fullmatch(token))


def _check_code_blocks(lines: list, rel_path: Path) -> list:
    """Check code block formatting and language identifiers."""
    display_rel_path = _display_rel_path(rel_path)
    errors = []
    in_frontmatter = bool(lines) and lines[0].strip() == '---'
    in_fence = False
    fence_char = ''
    fence_len = 0
    lang = ''
    lang_line = 0
    block_lines: List[str] = []

    for line_no, line in enumerate(lines, 1):
        if in_frontmatter:
            if line_no != 1 and line.strip() == '---':
                in_frontmatter = False
            continue
        fence_match = FENCE_RE.match(line)
        if fence_match:
            fence_chars = fence_match.group(1)
            tail = fence_match.group(2).strip() if fence_match.group(2) else ''
            if not in_fence:
                in_fence = True
                fence_char = fence_chars[0]
                fence_len = len(fence_chars)
                block_lines = []
                lang = tail.split()[0] if tail else ''
                lang_line = line_no
                if fence_char == '~':
                    errors.append(
                        f'{display_rel_path}:{line_no} code fences must use backticks, not tildes'
                    )
                if not lang:
                    errors.append(
                        f'{display_rel_path}:{line_no} code fence missing language identifier'
                    )
                else:
                    if len(tail.split()) > 1:
                        errors.append(
                            f'{display_rel_path}:{line_no} code fence language must be a single token'
                        )
                    if lang != lang.lower():
                        errors.append(
                            f'{display_rel_path}:{line_no} code fence language must be lowercase'
                        )
                    if not _is_allowed_fence_lang(lang):
                        errors.append(
                            f'{display_rel_path}:{line_no} unsupported code fence language "{lang}"'
                        )
                continue
            if fence_chars[0] == fence_char and len(fence_chars) >= fence_len:
                if tail:
                    errors.append(
                        f'{display_rel_path}:{line_no} closing code fence must not include trailing text'
                    )
                if block_lines:
                    if block_lines[0].strip() == '':
                        errors.append(
                            f'{display_rel_path}:{lang_line} code block starts with a blank line'
                        )
                    if block_lines[-1].strip() == '':
                        errors.append(
                            f'{display_rel_path}:{lang_line} code block ends with a blank line'
                        )
                in_fence = False
                fence_char = ''
                fence_len = 0
                lang = ''
                lang_line = 0
                block_lines = []
                continue
            continue

        if not in_fence:
            continue
        block_lines.append(line)
        stripped = line.lstrip()
        if lang == 'bash':
            if stripped.startswith(BASH_PROMPT_PREFIXES):
                errors.append(f'{display_rel_path}:{line_no} bash blocks must not include prompts')
            if stripped.startswith('>>>'):
                errors.append(
                    f'{display_rel_path}:{line_no} bash blocks must not include REPL prompts'
                )
        if lang == 'powershell' and stripped.startswith(POWERSHELL_PROMPT_PREFIXES):
            errors.append(
                f'{display_rel_path}:{line_no} powershell blocks must not include prompts'
            )

    if in_fence:
        errors.append(f'{display_rel_path}:{lang_line} unclosed code fence')

    return errors


def _scan_fences_and_headings(lines: list, rel_path: Path) -> list:
    """Return scan fences and headings."""
    display_rel_path = _display_rel_path(rel_path)
    errors = []
    fence = None
    fence_len = 0
    for line_no, line in enumerate(lines, 1):
        fence_match = FENCE_RE.match(line)
        if fence_match:
            fence_chars = fence_match.group(1)
            if fence is None:
                fence = fence_chars[0]
                fence_len = len(fence_chars)
            elif fence_chars[0] == fence and len(fence_chars) >= fence_len:
                fence = None
                fence_len = 0
            continue

        if fence is not None:
            continue

        stripped = line.lstrip()
        error = _heading_space_error(rel_path, line_no, stripped)
        if error:
            errors.append(error.replace(_display_rel_path(rel_path), display_rel_path, 1))

    return errors


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
