#!/usr/bin/env python
"""Check internal markdown anchor links in docs.

Exit codes:
  0: no broken links
  1: broken links found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from di_effect_tooling.docs.paths import DOCS_DIRNAME
from di_effect_tooling.docs.paths import SSOT_DIRNAME
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_docs_root
from di_effect_tooling.docs.paths import resolve_ssot_roots
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_CODE_FENCE_RE
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_DEFAULT_ONLY_READMES
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_DEFAULT_ROOT
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_HEADING_RE
from di_effect_tooling.repo.doc_anchors_policy import DOC_ANCHORS_LINK_RE
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


HEADING_RE = DOC_ANCHORS_HEADING_RE
LINK_RE = DOC_ANCHORS_LINK_RE
CODE_FENCE_RE = DOC_ANCHORS_CODE_FENCE_RE

_DEFAULTS = SimpleNamespace(
    root=DOC_ANCHORS_DEFAULT_ROOT,
    include_archive=DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE,
    include_translation_backup=DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP,
    exclude_dirs=','.join(DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS),
    only_readmes=DOC_ANCHORS_DEFAULT_ONLY_READMES,
    redirects='docs/_meta/redirects.toml',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check internal markdown anchors.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        _DEFAULTS.root,
        '--root',
        help='Docs root to scan.',
    ),
    include_archive: bool = typer.Option(
        _DEFAULTS.include_archive,
        '--include-archive',
        help='Include docs archives in scan.',
    ),
    include_translation_backup: bool = typer.Option(
        _DEFAULTS.include_translation_backup,
        '--include-translation-backup',
        help='Include translation backup folders.',
    ),
    exclude_dirs: str = typer.Option(
        _DEFAULTS.exclude_dirs,
        '--exclude-dirs',
        help='Comma-separated directory names to exclude.',
    ),
    only_readmes: bool = typer.Option(
        _DEFAULTS.only_readmes,
        '--only-readmes',
        help='Scan only README.md files under root.',
    ),
    redirects: str = typer.Option(
        _DEFAULTS.redirects,
        '--redirects',
        help='Redirect map TOML path for migrated docs.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the anchor checker with CLI options."""
    args = prepare_cli_args(
        ctx,
        root=root,
        include_archive=include_archive,
        include_translation_backup=include_translation_backup,
        exclude_dirs=exclude_dirs,
        only_readmes=only_readmes,
        redirects=redirects,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _strip_code_fences(text: str) -> str:
    """Remove fenced code blocks from markdown text."""
    return cast(str, CODE_FENCE_RE.sub('', text))


def _slugify_heading(text: str, slugify: Callable[[str], str]) -> str:
    """Normalize a heading line before applying slugify."""
    text = re.sub(r'\s+#*\s*$', '', text).strip()
    text = re.sub(r'<[A-Za-z/][^>]*>', '', text)
    return slugify(text)


def _iter_md_files(
    root: Path,
    include_archive: bool,
    include_translation_backup: bool,
    exclude_dirs: Set[str],
    paths: Optional[List[Path]],
    repo: Path,
) -> Iterable[Path]:
    """Yield markdown files under root honoring include/exclude rules."""
    candidates = resolve_doc_paths(root, paths=paths, repo_root=repo)
    for path in candidates:
        if _is_excluded_part(path, exclude_dirs):
            continue
        if not include_archive and 'archive' in path.parts:
            continue
        if is_translation_backup(path) and not include_translation_backup:
            continue
        yield path


def _build_heading_slugs(
    md_files: Iterable[Path],
    slugify: Callable[[str], str],
) -> Dict[Path, Set[str]]:
    """Build a map of markdown paths to their heading slugs."""
    heading_slugs: Dict[Path, Set[str]] = {}
    for path in md_files:
        heading_slugs[path.resolve()] = _load_heading_slugs(path, slugify)
    return heading_slugs


def _load_heading_slugs(path: Path, slugify: Callable[[str], str]) -> Set[str]:
    """Extract slugified headings for a markdown file."""
    used: Dict[str, int] = {}
    slugs: Set[str] = set()
    for line in read_lines(path, encoding='utf-8'):
        match = HEADING_RE.match(line)
        if not match:
            continue
        slug = _slugify_heading(match.group(2), slugify)
        base = slug
        count = used.get(base, 0)
        if count:
            slug = f'{base}-{count}'
        used[base] = count + 1
        slugs.add(slug)
    return slugs


def _is_external(target: str) -> bool:
    """Return True when the target is an absolute URL."""
    return bool(re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*://', target))


def _should_skip_file_target(file_part: str) -> bool:
    """Return True when the link points to a non-markdown file."""
    return bool(file_part and Path(file_part).suffix and not file_part.lower().endswith('.md'))


def _normalize_exclude_dirs(raw: str) -> Set[str]:
    """Parse and normalize the exclude directory list."""
    parts = {part.strip() for part in raw.split(',') if part.strip()}
    parts.update(DEFAULT_SKIP_PARTS)
    return {part.lower() for part in parts}


def _is_excluded_part(path: Path, exclude_dirs: Set[str]) -> bool:
    """Return True when any path segment is excluded."""
    return bool(exclude_dirs and any(part.lower() in exclude_dirs for part in path.parts))


def _is_under_root(path: Path, root: Path) -> bool:
    """Return True when path is under root."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _resolve_repo_scan_path(path: Path, repo: Path) -> Path:
    """Resolve one CLI path against the repository root when needed."""
    return path.resolve() if path.is_absolute() else (repo / path).resolve()


def _resolve_missing_root_fallback(
    root_value: str, *, paths: List[Path], repo: Path
) -> Optional[Path]:
    """Return a current-layout fallback when the legacy SSOT root is absent."""
    requested_root = str(root_value).strip().replace('\\', '/').lstrip('./')
    legacy_root = '{0}/{1}'.format(DOCS_DIRNAME, SSOT_DIRNAME)
    if requested_root != legacy_root:
        return None
    docs_root = resolve_docs_root(DOCS_DIRNAME, repo_root=repo)
    if not docs_root.exists():
        return None
    if not paths:
        return cast(Optional[Path], docs_root)
    selected = []
    for scan_root in resolve_ssot_roots(repo_root=repo):
        if any(_is_under_root(_resolve_repo_scan_path(path, repo), scan_root) for path in paths):
            selected.append(scan_root)
    if len(selected) == 1:
        return cast(Optional[Path], selected[0])
    return cast(Optional[Path], docs_root)


def _is_anchor_target_allowed(
    path: Path,
    root: Path,
    *,
    exclude_dirs: Set[str],
    include_archive: bool,
    include_translation_backup: bool,
) -> bool:
    """Return True when an anchor target should be checked."""
    if not _is_under_root(path, root):
        return False
    if _is_excluded_part(path, exclude_dirs):
        return False
    if not include_archive and 'archive' in path.parts:
        return False
    return not (is_translation_backup(path) and not include_translation_backup)


def _split_target(target: str) -> Tuple[str, str]:
    """Split a markdown target into file and anchor parts."""
    if '#' in target:
        file_part, anchor = target.split('#', 1)
    else:
        file_part, anchor = target, ''
    if file_part and '?' in file_part:
        file_part = file_part.split('?', 1)[0]
    return file_part, anchor


def _resolve_target_path(path: Path, file_part: str) -> Path:
    """Resolve a target path relative to the source file."""
    return path.resolve() if file_part == '' else (path.parent / file_part).resolve()


def _ensure_heading_slugs(
    target_path: Path,
    heading_slugs: Dict[Path, Set[str]],
    slugify: Callable[[str], str],
    *,
    root: Path,
    exclude_dirs: Set[str],
    include_archive: bool,
    include_translation_backup: bool,
) -> Set[str]:
    """Ensure heading slugs are loaded for a target path."""
    if target_path not in heading_slugs and _is_anchor_target_allowed(
        target_path,
        root,
        exclude_dirs=exclude_dirs,
        include_archive=include_archive,
        include_translation_backup=include_translation_backup,
    ):
        heading_slugs[target_path] = _load_heading_slugs(target_path, slugify)
    return heading_slugs.get(target_path, set())


def _check_link_target(
    *,
    path: Path,
    target: str,
    heading_slugs: Dict[Path, Set[str]],
    slugify: Callable[[str], str],
    root: Path,
    exclude_dirs: Set[str],
    include_archive: bool,
    include_translation_backup: bool,
    redirects: List[Dict[str, str]],
) -> Optional[Tuple[Path, str, str]]:
    """Validate a link target and return a broken-link record."""
    if not target or _is_external(target):
        return None
    file_part, anchor = _split_target(target)
    if _should_skip_file_target(file_part):
        return None
    target_path = _resolve_target_path(path, file_part)
    if not target_path.exists():
        redirected = _resolve_redirected_target(
            path=path,
            file_part=file_part,
            anchor=anchor,
            root=root,
            redirects=redirects,
        )
        if redirected is not None:
            file_part, anchor = _split_target(redirected)
            target_path = (root / file_part).resolve()
    if not target_path.exists():
        return (path, target, 'missing file')
    if not anchor:
        return None
    if not _is_anchor_target_allowed(
        target_path,
        root,
        exclude_dirs=exclude_dirs,
        include_archive=include_archive,
        include_translation_backup=include_translation_backup,
    ):
        return None
    slugs = _ensure_heading_slugs(
        target_path,
        heading_slugs,
        slugify,
        root=root,
        exclude_dirs=exclude_dirs,
        include_archive=include_archive,
        include_translation_backup=include_translation_backup,
    )
    if anchor.lower() not in slugs:
        return (path, target, f'missing anchor in {target_path}')
    return None


def _find_broken_links(
    md_files: Iterable[Path],
    heading_slugs: Dict[Path, Set[str]],
    slugify: Callable[[str], str],
    *,
    root: Path,
    exclude_dirs: Set[str],
    include_archive: bool,
    include_translation_backup: bool,
    redirects: List[Dict[str, str]],
) -> List[Tuple[Path, str, str]]:
    """Return all broken anchor link records for the scan."""
    broken: List[Tuple[Path, str, str]] = []
    for path in md_files:
        text = _strip_code_fences(read_text(path, encoding='utf-8'))
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            result = _check_link_target(
                path=path,
                target=target,
                heading_slugs=heading_slugs,
                slugify=slugify,
                root=root,
                exclude_dirs=exclude_dirs,
                include_archive=include_archive,
                include_translation_backup=include_translation_backup,
                redirects=redirects,
            )
            if result:
                broken.append(result)
    return broken


def _resolve_redirected_target(
    *,
    path: Path,
    file_part: str,
    anchor: str,
    root: Path,
    redirects: List[Dict[str, str]],
) -> Optional[str]:
    """Resolve a missing file target through redirect metadata."""
    if not redirects or not file_part:
        return None
    candidate = _resolve_target_path(path, file_part)
    try:
        rel_target = candidate.relative_to(root).as_posix()
    except ValueError:
        return None
    target = rel_target + ('#{0}'.format(anchor) if anchor else '')
    redirected = resolve_redirect_target(target, redirects)
    if redirected == target:
        return None
    redirected_file, redirected_anchor = _split_target(redirected)
    redirected_path = (root / redirected_file).resolve()
    if not redirected_path.exists():
        return None
    rel_from_source = Path(os.path.relpath(str(redirected_path), str(path.parent))).as_posix()
    return rel_from_source + ('#{0}'.format(redirected_anchor) if redirected_anchor else '')


def _run(args) -> int:
    """Run."""
    repo = repo_root()
    root = resolve_docs_root(args.root, repo_root=repo)
    if not root.exists():
        fallback_root = _resolve_missing_root_fallback(args.root, paths=args.paths, repo=repo)
        if fallback_root is None:
            emit_check_error('Doc anchors', reason='root not found: {0}'.format(root))
            return 2
        root = fallback_root
    try:
        from myst_parser.mdit_to_docutils.base import default_slugify
    except ImportError:
        emit_check_error('Doc anchors', reason='myst_parser is required to check doc anchors')
        return 2
    slugify = default_slugify

    exclude_dirs = _normalize_exclude_dirs(args.exclude_dirs)
    redirects_path = resolve_docs_root(args.redirects, repo_root=repo)
    redirects = load_redirect_entries(redirects_path)

    if args.only_readmes:
        candidates = resolve_doc_paths(root, paths=args.paths, repo_root=repo)
        md_files = [
            path
            for path in candidates
            if path.name == 'README.md'
            and (args.include_archive or 'archive' not in path.parts)
            and (args.include_translation_backup or not is_translation_backup(path))
            and not _is_excluded_part(path, exclude_dirs)
            and _is_under_root(path, root)
        ]
    else:
        md_files = list(
            _iter_md_files(
                root,
                args.include_archive,
                args.include_translation_backup,
                exclude_dirs,
                args.paths,
                repo,
            )
        )

    heading_slugs = _build_heading_slugs(md_files, slugify)
    broken = _find_broken_links(
        md_files,
        heading_slugs,
        slugify,
        root=root,
        exclude_dirs=exclude_dirs,
        include_archive=args.include_archive,
        include_translation_backup=args.include_translation_backup,
        redirects=redirects,
    )

    if not broken:
        emit_check_success('Doc anchors')
        return 0

    emit_check_failure_report(
        'Doc anchors',
        issues=['{0} -> {1} ({2})'.format(src, target, reason) for src, target, reason in broken],
        hint='update links or headings so markdown anchor targets resolve within the selected docs root',
    )
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return int(run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
