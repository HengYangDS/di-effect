#!/usr/bin/env python3
"""
Check documentation internal links for broken references.

This script validates all markdown links in docs/ to ensure:
1. Internal links point to existing files
2. Anchor links match actual headings
3. No broken cross-references between documents

Usage:
    python scripts/lint/check_doc_links.py
    python scripts/lint/check_doc_links.py --fix  # Auto-fix relative paths
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import List
from typing import Optional
from urllib.parse import unquote

from scripts._shared._script_utils import repo_root
from scripts._shared._script_utils import normalize_path
from scripts._shared._text_io import read_text

# ============================================================================
# Config
# ============================================================================

MAX_WARNINGS = 10
DEFAULT_MAX_JOBS = 8

# ============================================================================
# Helpers
# ============================================================================


class _LinkChecker:
    """Check markdown links for broken references."""

    def __init__(self, docs_root: Path):
        self.docs_root = docs_root
        self.project_root = docs_root.parent  # Allow links to project root
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.checked_files = 0
        self.checked_links = 0
        self.broken_links = 0

    def check_all(self, *, jobs: int = 0) -> bool:
        """Check all markdown files in docs/."""
        return self.check_files(list(self.docs_root.rglob('*.md')), jobs=jobs)

    def check_files(self, md_files: List[Path], *, jobs: int = 0) -> bool:
        """Check a list of markdown files."""
        self.checked_files = len(md_files)
        if not md_files:
            return True
        worker_count = _resolve_jobs(jobs, len(md_files))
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

            # Skip external links
            if link_url.startswith(('http://', 'https://', 'mailto:', '#')):
                continue

            # Skip Python format placeholders and example URLs in code samples
            if '{' in link_url and '}' in link_url:
                continue
            if link_url in ('unresolved', 'undefined', 'placeholder', 'example'):
                continue

            # Parse link parts
            if '#' in link_url:
                file_part, anchor_part = link_url.split('#', 1)
            else:
                file_part = link_url
                anchor_part = None

            # Check file reference
            if file_part:
                target_path = self._resolve_path(file_path, file_part)
                if not target_path or not target_path.exists():
                    broken_links += 1
                    errors.append(
                        f'BROKEN LINK: {file_path.relative_to(self.docs_root)}\n'
                        f'  Link: [{link_text}]({link_url})\n'
                        f'  Target: {target_path.relative_to(self.docs_root) if target_path else file_part} (NOT FOUND)'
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
            if not str(target_path).startswith(str(self.project_root)):
                return None

            return target_path
        except Exception:
            return None

    def _check_anchor(
        self,
        source_file: Path,
        target_file: Path,
        anchor: str,
        link_text: str,
        link_url: str,
    ) -> Optional[str]:
        """Check if anchor exists in target markdown file."""
        try:
            target_content = read_text(target_file, encoding='utf-8')
        except UnicodeDecodeError:
            target_content = read_text(target_file, encoding='utf-8-sig')

        # Find all headings in target file
        heading_pattern = r'^#{1,6}\s+(.+)$'
        headings = re.findall(heading_pattern, target_content, re.MULTILINE)

        # Convert headings to anchor format
        valid_anchors = {self._heading_to_anchor(h) for h in headings}

        if anchor not in valid_anchors:
            return (
                f'BROKEN ANCHOR: {source_file.relative_to(self.docs_root)}\n'
                f'  Link: [{link_text}]({link_url})\n'
                f'  Target: {target_file.relative_to(self.docs_root)}#{anchor}\n'
                f'  Available anchors: {", ".join(sorted(valid_anchors)[:5])}'
            )
        return None

    @staticmethod
    def _heading_to_anchor(heading: str) -> str:
        """Convert markdown heading to anchor format."""
        # Remove markdown formatting
        heading = re.sub(r'[*_`]', '', heading)
        # Convert to lowercase
        heading = heading.lower()
        # Replace spaces and special chars with hyphens
        heading = re.sub(r'[^\w\s-]', '', heading)
        heading = re.sub(r'[\s_]+', '-', heading)
        # Remove leading/trailing hyphens
        return heading.strip('-')

    def print_report(self) -> None:
        """Print link check report."""
        print('\n' + '=' * 80)
        print('DOCUMENTATION LINK CHECK REPORT')
        print('=' * 80)
        print(f'\nFiles checked: {self.checked_files}')
        print(f'Links checked: {self.checked_links}')
        print(f'Broken links: {self.broken_links}')
        print(f'Broken anchors: {len(self.warnings)}')

        if self.errors:
            print(f'\n{"=" * 80}')
            print(f'BROKEN LINKS ({len(self.errors)}):')
            print('=' * 80)
            for error in self.errors:
                print(f'\n{error}')

        if self.warnings:
            print(f'\n{"=" * 80}')
            print(f'BROKEN ANCHORS ({len(self.warnings)}):')
            print('=' * 80)
            for warning in self.warnings[:MAX_WARNINGS]:
                print(f'\n{warning}')
            if len(self.warnings) > MAX_WARNINGS:
                print(f'\n... and {len(self.warnings) - MAX_WARNINGS} more')

        if not self.errors and not self.warnings:
            print('\n[OK] ALL LINKS VALID - No broken links or anchors found!')
        else:
            print(
                f'\n[WARNING] Found {len(self.errors)} broken links and {len(self.warnings)} broken anchors'
            )


def _resolve_md_files(root: Path, docs_root: Path, paths: List[Path]) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        if str(path).startswith('--'):
            continue
        resolved = normalize_path(path, root)
        if resolved.is_dir():
            candidates = resolved.rglob('*.md')
        elif resolved.suffix.lower() == '.md':
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            try:
                candidate.relative_to(docs_root)
            except ValueError:
                continue
            if candidate not in seen:
                seen.add(candidate)
                expanded.append(candidate)
    return expanded


def _resolve_jobs(jobs: int, total: int) -> int:
    if total <= 1:
        return total
    if jobs > 0:
        return min(jobs, total)
    cpu_count = os.cpu_count() or 1
    return max(1, min(DEFAULT_MAX_JOBS, cpu_count, total))


def _parse_jobs(argv: List[str]) -> int:
    for idx, arg in enumerate(argv):
        if arg in ('--jobs', '-j') and idx + 1 < len(argv):
            try:
                return max(0, int(argv[idx + 1]))
            except ValueError:
                return 0
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Main entry point."""
    project_root = repo_root()
    docs_root = project_root / 'docs'

    if not docs_root.exists():
        print(f'ERROR: docs/ directory not found at {docs_root}')
        return 1

    paths = [Path(item) for item in sys.argv[1:] if not item.startswith('--')]
    jobs = _parse_jobs(sys.argv)
    checker = _LinkChecker(docs_root)
    if paths:
        md_files = _resolve_md_files(project_root, docs_root, paths)
        success = checker.check_files(md_files, jobs=jobs)
    else:
        success = checker.check_all(jobs=jobs)
    checker.print_report()

    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
