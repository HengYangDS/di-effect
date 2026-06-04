"""Shared documentation-quality runtime helpers.

Responsibility: provide small reusable scanners for concrete documentation quality modules.
Usage: import from concrete ``docs.quality`` and ``docs.content`` modules.
Boundary: helper logic only; no CLI registration or package-root exports.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.docs.runtime.paths import DOC_EXTENSIONS
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_CJK_RE = re.compile(r'[\u3400-\u9fff]')
_DEFAULT_MARKDOWN_ROOT = Path('docs')
_GOVERNED_MARKDOWN_ROOTS = (
    _DEFAULT_MARKDOWN_ROOT,
    Path('openspec/specs'),
)
PathGlobMatcher = Callable[[str, Sequence[str]], bool]

# ============================================================================
# Public API
# ============================================================================


def selected_markdown_paths(
    paths: Sequence[Path | str] | None,
    *,
    default_root: Path = _DEFAULT_MARKDOWN_ROOT,
    default_roots: Sequence[Path] | None = None,
    root: Path | None = None,
    path_glob_matcher: PathGlobMatcher = matches_any_path_glob,
) -> list[Path]:
    """Return selected Markdown paths for one documentation scan."""
    resolved_root = root or repo_root()
    raw_paths = [path if isinstance(path, Path) else Path(str(path)) for path in paths or ()]
    if not raw_paths:
        roots = tuple(default_roots or (default_root,))
        return _resolve_default_markdown_paths(resolved_root, roots)
    selected_paths = expand_markdown_path_selectors(
        raw_paths,
        root=resolved_root,
        path_glob_matcher=path_glob_matcher,
    )
    return iter_repo_paths_by_suffix(
        resolved_root,
        selected_paths,
        suffixes=sorted(ext.lower() for ext in DOC_EXTENSIONS),
    )


def default_markdown_roots(*, include_ssot: bool) -> tuple[Path, ...]:
    """Return default Markdown roots for one formatting/check surface."""
    if include_ssot:
        return _GOVERNED_MARKDOWN_ROOTS
    return (_DEFAULT_MARKDOWN_ROOT,)


def expand_markdown_path_selectors(
    paths: Sequence[Path],
    *,
    root: Path,
    path_glob_matcher: PathGlobMatcher = matches_any_path_glob,
) -> list[Path]:
    """Expand repo-relative glob selectors while preserving literal paths."""
    literal_paths: list[Path] = []
    glob_selectors: list[str] = []
    for path in paths:
        selector = format_path(path, root)
        if _is_path_glob_selector(selector):
            glob_selectors.append(selector)
            continue
        literal_paths.append(path)
    if not glob_selectors:
        return literal_paths
    expanded = [
        path
        for path in iter_repo_paths_by_suffix(root, suffixes=DOC_EXTENSIONS)
        if path_glob_matcher(path.relative_to(root).as_posix(), glob_selectors)
    ]
    return [*literal_paths, *expanded]


def emit_findings(
    title: str,
    findings: Sequence[str],
    *,
    hint: str = '',
    rows: Sequence[tuple[str, object]] = (),
    success_detail: str | None = None,
) -> int:
    """Emit a check report for one finding list."""
    return emit_issue_check_outcome(
        title,
        issues=list(findings),
        rows=rows,
        hint=hint or None,
        success_detail=success_detail,
    )


def count_cjk_lines(paths: Iterable[Path]) -> list[str]:
    """Return CJK-text findings for the selected paths."""
    findings: list[str] = []
    for path in paths:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        for line_no, line in enumerate(lines, start=1):
            if _CJK_RE.search(line):
                findings.append(f'{path}:{line_no}: contains CJK text')
    return findings


def run_simple_scan(
    args: object,
    *,
    title: str,
    path_glob_matcher: PathGlobMatcher = matches_any_path_glob,
) -> int:
    """Run a basic selected-Markdown scan."""
    root = repo_root()
    matcher = getattr(args, 'path_glob_matcher', path_glob_matcher)
    if not callable(matcher):
        matcher = path_glob_matcher
    raw_paths = getattr(args, 'paths', None)
    paths = selected_markdown_paths(raw_paths, path_glob_matcher=matcher)
    if not paths:
        emit_check_skip(title, reason='no markdown files selected')
        return 0
    detail = f'{len(paths)} markdown file(s) scanned'
    cache_key = markdown_check_cache.cache_key_for_simple_scan(title, args)
    cache_spec = (
        markdown_check_cache.cache_spec_for_key(cache_key) if cache_key is not None else None
    )
    if cache_spec is None:
        emit_check_success(title, detail=detail)
        return 0
    return run_fingerprint_check(
        title=title,
        root=root,
        cache_env=cache_spec.cache_env,
        cache_path_env=cache_spec.cache_path_env,
        default_path=cache_spec.default_path,
        cache_version=cache_spec.version,
        cache_key=cache_spec.key,
        fingerprint_provider=lambda: markdown_check_cache.compute_markdown_check_fingerprint(
            root,
            key=cache_spec.key,
            selected_paths=paths,
            raw_paths=raw_paths or (),
            option_tokens=markdown_check_cache.option_tokens_for_args(args),
        ),
        run_check=lambda _cache_state: emit_check_success(title, detail=detail) or 0,
        value=getattr(args, 'cache', None),
        path_value=getattr(args, 'cache_path', None),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _is_path_glob_selector(selector: str) -> bool:
    return any(char in selector for char in '*?[')


def _resolve_default_markdown_paths(root: Path, roots: Sequence[Path]) -> list[Path]:
    selected_roots = [
        candidate for raw in roots if (candidate := _resolve_default_root(root, raw)).exists()
    ]
    if not selected_roots:
        return []
    return iter_repo_paths_by_suffix(
        root,
        selected_roots,
        suffixes=sorted(ext.lower() for ext in DOC_EXTENSIONS),
    )


def _resolve_default_root(root: Path, path: Path) -> Path:
    return path if path.is_absolute() else root / path
