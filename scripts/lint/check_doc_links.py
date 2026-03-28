#!/usr/bin/env python3
"""Check documentation internal links for broken references.

This script validates all markdown links in docs/ to ensure:
1. Internal links point to existing files
2. Anchor links match actual headings
3. No broken cross-references between documents

Usage:
    python scripts/lint/check_doc_links.py
    python scripts/lint/check_doc_links.py --jobs 8
    python scripts/lint/check_doc_links.py --changed-only --base <diff-base> --head HEAD
"""

# ============================================================================
# Imports
# ============================================================================

import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from urllib.parse import unquote

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_worker_count
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.lint.gate_policy import DOC_LINKS_DEFAULT_ROOT
from di_effect_tooling.repo.root import repo_root

try:
    from myst_parser.mdit_to_docutils.base import default_slugify as _myst_default_slugify
except ImportError:  # pragma: no cover - fallback used only when optional dependency is absent
    _myst_default_slugify = None

# ============================================================================
# Config
# ============================================================================

MAX_WARNINGS = 10
DEFAULT_MAX_JOBS = 8

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check documentation internal links for broken references.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to the configured root).',
)

ROOT_OPTION = typer.Option(
    None,
    '--root',
    help='Root path to scan (defaults to policy value).',
)

JOBS_OPTION = typer.Option(
    0,
    '--jobs',
    '-j',
    help='Number of parallel workers (0 = auto).',
)

CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Check only changed markdown files under docs/.',
)

BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Git base ref for changed-only diff.',
)

HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Git head ref for changed-only diff.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    root: Optional[Path] = ROOT_OPTION,
    jobs: int = JOBS_OPTION,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        paths=paths,
        root=root,
        jobs=jobs,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    project_root = repo_root()
    scan_root = _resolve_scan_root(project_root, args.root)
    if not scan_root.exists():
        emit_line(f'ERROR: scan root not found at {scan_root}')
        return 1

    resolved_paths = list(args.paths or [])
    jobs = max(0, int(args.jobs or 0))
    checker = _LinkChecker(scan_root=scan_root, project_root=project_root)
    md_files = None
    if args.changed_only:
        changed_docs = _resolve_changed_docs(
            project_root,
            scan_root,
            base=args.base,
            head=args.head,
        )
        if changed_docs is None:
            emit_line('Unable to resolve git diff; falling back to full scan.')
        elif not changed_docs:
            emit_line('No changed markdown files under the scan root.')
            return 0
        else:
            changed_set = {path.resolve() for path in changed_docs}
            if resolved_paths:
                scoped = resolve_doc_paths(
                    scan_root,
                    paths=resolved_paths,
                    repo_root=project_root,
                    extensions=('.md',),
                )
                md_files = [path for path in scoped if path.resolve() in changed_set]
            else:
                md_files = changed_docs
            if not md_files:
                emit_line('No changed markdown files under the scan root.')
                return 0

    if md_files is None:
        if resolved_paths:
            md_files = resolve_doc_paths(
                scan_root,
                paths=resolved_paths,
                repo_root=project_root,
                extensions=('.md',),
            )
            success = checker.check_files(md_files, jobs=jobs)
        else:
            success = checker.check_all(jobs=jobs)
    else:
        success = checker.check_files(md_files, jobs=jobs)
    checker.print_report()

    return 0 if success else 1


# ============================================================================
# Helpers
# ============================================================================


class _LinkChecker:
    """Check markdown links for broken references."""

    def __init__(self, *, scan_root: Path, project_root: Path):
        self.scan_root = scan_root
        self.project_root = project_root
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.checked_files = 0
        self.checked_links = 0
        self.broken_links = 0

    def check_all(self, *, jobs: int = 0) -> bool:
        """Check all markdown files in scan root."""
        md_files = resolve_doc_paths(self.scan_root, extensions=('.md',))
        return self.check_files(md_files, jobs=jobs)

    def check_files(self, md_files: List[Path], *, jobs: int = 0) -> bool:
        """Check a list of markdown files."""
        self.checked_files = len(md_files)
        if not md_files:
            return True
        worker_count = resolve_worker_count(jobs, len(md_files), default_max=DEFAULT_MAX_JOBS)
        if worker_count <= 1:
            for md_file in md_files:
                self._accumulate(self._check_file(md_file))
        else:
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                futures = {
                    executor.submit(self._check_file, md_file): md_file for md_file in md_files
                }
                for future in as_completed(futures):
                    self._accumulate(future.result())
        return len(self.errors) == 0

    def _accumulate(self, result: tuple) -> None:
        errors, warnings, checked_links, broken_links = result
        self.errors.extend(errors)
        self.warnings.extend(warnings)
        self.checked_links += checked_links
        self.broken_links += broken_links

    def _check_file(self, file_path: Path) -> tuple:
        """Check all links in a single markdown file."""
        errors: List[str] = []
        warnings: List[str] = []
        checked_links = 0
        broken_links = 0
        try:
            content = read_text(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            # Try with BOM
            content = read_text(file_path, encoding='utf-8-sig')

        # Find all markdown links: [text](url)
        link_pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
        matches = re.finditer(link_pattern, content)

        for match in matches:
            link_text = match.group(1)
            link_url = match.group(2)
            checked_links += 1

            if self._should_skip_link(link_url):
                continue

            file_part, anchor_part = self._split_link(link_url)

            # Check file reference
            if file_part:
                target_path = self._resolve_path(file_path, file_part)
                if not target_path or not target_path.exists():
                    broken_links += 1
                    errors.append(
                        f'BROKEN LINK: {self._display_path(file_path)}\n'
                        f'  Link: [{link_text}]({link_url})\n'
                        f'  Target: {self._display_path(target_path) if target_path else file_part} (NOT FOUND)'
                    )
                elif anchor_part and target_path.suffix == '.md':
                    # Check anchor exists in target file
                    warning = self._check_anchor(
                        file_path,
                        target_path,
                        anchor_part,
                        link_text,
                        link_url,
                    )
                    if warning:
                        warnings.append(warning)
        return errors, warnings, checked_links, broken_links

    @staticmethod
    def _should_skip_link(link_url: str) -> bool:
        if link_url.startswith(('http://', 'https://', 'mailto:', '#')):
            return True
        if '{' in link_url and '}' in link_url:
            return True
        return link_url in ('unresolved', 'undefined', 'placeholder', 'example')

    @staticmethod
    def _split_link(link_url: str) -> Tuple[str, Optional[str]]:
        if '#' in link_url:
            file_part, anchor_part = link_url.split('#', 1)
            return file_part, anchor_part
        return link_url, None

    def _resolve_path(self, source_file: Path, relative_url: str) -> Optional[Path]:
        """Resolve relative link to absolute path."""
        try:
            # Decode URL encoding (%20 -> space, etc.)
            relative_url = unquote(relative_url)

            # Remove leading ./
            if relative_url.startswith('./'):
                relative_url = relative_url[2:]

            # Resolve relative to source file's directory
            source_dir = source_file.parent
            target_path = (source_dir / relative_url).resolve()

            # Allow links to project root (for pyproject.toml, tox.ini, etc.)
            try:
                target_path.relative_to(self.project_root)
            except ValueError:
                return None

            return target_path
        except Exception:
            return None

    def _display_path(self, path: Path) -> str:
        """Format a path relative to scan root (or project root fallback)."""
        try:
            return path.relative_to(self.scan_root).as_posix()
        except ValueError:
            try:
                return path.relative_to(self.project_root).as_posix()
            except ValueError:
                return path.as_posix()

    def _check_anchor(
        self,
        source_file: Path,
        target_file: Path,
        anchor: str,
        link_text: str,
        link_url: str,
    ) -> Optional[str]:
        """Check if anchor exists in target markdown file."""
        valid_anchors = _load_anchors(target_file)
        normalized_anchor = anchor.lower()
        if normalized_anchor not in valid_anchors:
            return (
                f'BROKEN ANCHOR: {self._display_path(source_file)}\n'
                f'  Link: [{link_text}]({link_url})\n'
                f'  Target: {self._display_path(target_file)}#{anchor}\n'
                f'  Available anchors: {", ".join(sorted(valid_anchors)[:5])}'
            )
        return None

    @staticmethod
    def _heading_to_anchor(heading: str) -> str:
        """Convert markdown heading to anchor format."""
        heading = re.sub(r'\s+#*\s*$', '', heading).strip()
        heading = re.sub(r'<[A-Za-z/][^>]*>', '', heading)
        if _myst_default_slugify is not None:
            return _myst_default_slugify(heading)
        # Remove markdown formatting markers while preserving underscores used in identifiers.
        heading = re.sub(r'[*`]', '', heading)
        # Convert to lowercase.
        heading = heading.lower()
        # Remove non-word punctuation; keep underscores to match common markdown sluggers.
        heading = re.sub(r'[^\w\s-]', '', heading)
        # Convert spaces to hyphens and keep leading hyphen when emoji/symbol prefixes are stripped.
        return re.sub(r'\s+', '-', heading)

    def print_report(self) -> None:
        """Print link check report."""
        emit_line('\n' + '=' * 80)
        emit_line('DOCUMENTATION LINK CHECK REPORT')
        emit_line('=' * 80)
        emit_line(f'\nFiles checked: {self.checked_files}')
        emit_line(f'Links checked: {self.checked_links}')
        emit_line(f'Broken links: {self.broken_links}')
        emit_line(f'Broken anchors: {len(self.warnings)}')

        if self.errors:
            emit_line(f'\n{"=" * 80}')
            emit_line(f'BROKEN LINKS ({len(self.errors)}):')
            emit_line('=' * 80)
            for error in self.errors:
                emit_line(f'\n{error}')

        if self.warnings:
            emit_line(f'\n{"=" * 80}')
            emit_line(f'BROKEN ANCHORS ({len(self.warnings)}):')
            emit_line('=' * 80)
            for warning in self.warnings[:MAX_WARNINGS]:
                emit_line(f'\n{warning}')
            if len(self.warnings) > MAX_WARNINGS:
                emit_line(f'\n... and {len(self.warnings) - MAX_WARNINGS} more')

        if not self.errors and not self.warnings:
            emit_line('\n[OK] ALL LINKS VALID - No broken links or anchors found!')
        else:
            emit_line(
                f'\n[WARNING] Found {len(self.errors)} broken links and {len(self.warnings)} broken anchors'
            )


def _resolve_changed_docs(
    root: Path,
    scan_root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Resolve changed docs."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files: List[Path] = []
    seen = set()
    for rel in changed:
        if not rel.lower().endswith('.md'):
            continue
        path = (root / rel).resolve()
        try:
            path.relative_to(scan_root)
        except ValueError:
            continue
        if not path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        files.append(path)
    return sorted(files)


def _resolve_scan_root(project_root: Path, root_value: Optional[Path]) -> Path:
    """Resolve scan root from CLI override or policy default."""
    candidate = root_value if root_value is not None else Path(DOC_LINKS_DEFAULT_ROOT)
    if candidate.is_absolute():
        return candidate.resolve()
    return (project_root / candidate).resolve()


@lru_cache(maxsize=1024)
def _load_anchors(path: Path) -> Set[str]:
    """Load anchors."""
    try:
        target_content = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        target_content = read_text(path, encoding='utf-8-sig')

    heading_pattern = r'^#{1,6}\s+(.+)$'
    headings = re.findall(heading_pattern, target_content, re.MULTILINE)
    return {_LinkChecker._heading_to_anchor(h) for h in headings}


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Main entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
