"""Shared documentation-quality runtime helpers.

Responsibility: provide small reusable scanners for concrete documentation quality modules.
Usage: import from concrete ``docs.quality`` and ``docs.content`` modules.
Boundary: helper logic only; no CLI registration or package-root exports.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.docs.runtime.paths import DOC_EXTENSIONS
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_DOCS_ROOT = Path('docs')
_CJK_RE = re.compile(r'[\u3400-\u9fff]')
_GLOB_CHARS = frozenset('*?[')
PathGlobMatcher = Callable[[str, Sequence[str]], bool]

# ============================================================================
# Public API
# ============================================================================


def selected_markdown_paths(
    paths: Optional[Sequence[Union[Path, str]]],
    *,
    default_root: Path = DEFAULT_DOCS_ROOT,
    root: Optional[Path] = None,
    path_glob_matcher: PathGlobMatcher = matches_any_path_glob,
) -> List[Path]:
    """Return selected Markdown paths for one documentation scan."""
    resolved_root = root or repo_root()
    scan_root = resolved_root / default_root if not default_root.is_absolute() else default_root
    raw_paths = [path if isinstance(path, Path) else Path(str(path)) for path in paths or ()]
    if not raw_paths:
        return resolve_doc_paths(scan_root, paths=[scan_root], repo_root=resolved_root)
    selected_paths = expand_markdown_path_selectors(
        raw_paths,
        root=resolved_root,
        path_glob_matcher=path_glob_matcher,
    )
    return _resolve_explicit_markdown_paths(
        resolved_root,
        selected_paths,
        extensions=DOC_EXTENSIONS,
    )


def expand_markdown_path_selectors(
    paths: Sequence[Path],
    *,
    root: Path,
    path_glob_matcher: PathGlobMatcher = matches_any_path_glob,
) -> List[Path]:
    """Expand repo-relative glob selectors while preserving literal paths."""
    literal_paths: List[Path] = []
    glob_selectors: List[str] = []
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
    rows: Sequence[Tuple[str, object]] = (),
    success_detail: Optional[str] = None,
) -> int:
    """Emit a check report for one finding list."""
    return emit_issue_check_outcome(
        title,
        issues=list(findings),
        rows=rows,
        hint=hint or None,
        success_detail=success_detail,
    )


def no_op_success(title: str, detail: str = 'no findings') -> int:
    """Emit a successful no-op check result."""
    emit_check_success(title, detail=detail)
    return 0


def missing_scope_skip(title: str, paths: Optional[Sequence[Path]]) -> bool:
    """Return whether a scan should skip because no scope was selected."""
    _ = title
    if paths:
        return False
    return False


def count_cjk_lines(paths: Iterable[Path]) -> List[str]:
    """Return CJK-text findings for the selected paths."""
    findings: List[str] = []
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
        return no_op_success(title, detail=detail)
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
        run_check=lambda _cache_state: no_op_success(title, detail=detail),
        value=getattr(args, 'cache', None),
        path_value=getattr(args, 'cache_path', None),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_explicit_markdown_paths(
    root: Path,
    paths: Sequence[Path],
    *,
    extensions: Sequence[str],
) -> List[Path]:
    """Return explicit Markdown selections without forcing them under docs/."""
    normalized_exts = {ext.lower() for ext in extensions}
    if not normalized_exts:
        return []
    return iter_repo_paths_by_suffix(
        root,
        paths,
        suffixes=sorted(normalized_exts),
    )


def _is_path_glob_selector(selector: str) -> bool:
    return any(char in selector for char in _GLOB_CHARS)
