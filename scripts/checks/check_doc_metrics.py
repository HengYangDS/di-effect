#!/usr/bin/env python3
"""
Generate documentation metrics dashboard.

Generates comprehensive metrics about documentation quality and structure:
- File counts and distribution
- Size statistics
- Cross-reference density
- Metadata coverage
- Quality indicators

Usage:
    python scripts/checks/check_doc_metrics.py
    python scripts/checks/check_doc_metrics.py --json  # Output JSON format
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from scripts._shared._script_utils import repo_root
from scripts._shared._script_utils import normalize_path
from scripts._shared._text_io import read_text

# ============================================================================
# Config
# ============================================================================

SOFT_THRESHOLD = 500
HARD_THRESHOLD = 750
HEALTH_EXCELLENT_THRESHOLD = 95
HEALTH_GOOD_THRESHOLD = 80

# ============================================================================
# Helpers
# ============================================================================


class _DocMetricsCollector:
    """Collect comprehensive documentation metrics."""

    def __init__(self, docs_root: Path, *, paths: Optional[List[Path]] = None):
        self.docs_root = docs_root
        self.ssot_root = docs_root / 'ssot'
        self.research_root = docs_root / 'research'
        self.metrics: Dict[str, Any] = {}
        self._md_files, self._rst_files = _resolve_doc_files(
            docs_root,
            paths,
            repo_root(),
        )
        self._ssot_files = [path for path in self._md_files if _is_under(path, self.ssot_root)]
        self._research_files = [
            path for path in self._md_files if _is_under(path, self.research_root)
        ]
        self._readme_files = [path for path in self._md_files if path.name == 'README.md']

    def collect_all(self) -> Dict[str, Any]:
        """Collect all documentation metrics."""
        self.metrics = {
            'file_counts': self._collect_file_counts(),
            'size_distribution': self._collect_size_distribution(),
            'metadata_coverage': self._collect_metadata_coverage(),
            'link_density': self._collect_link_density(),
            'heading_distribution': self._collect_heading_distribution(),
            'largest_documents': self._collect_largest_documents(),
            'quality_indicators': self._collect_quality_indicators(),
        }
        return self.metrics

    def _collect_file_counts(self) -> Dict[str, int]:
        """Count files by category."""
        counts = {
            'total_md': len(self._md_files),
            'total_rst': len(self._rst_files),
            'ssot_docs': len(self._ssot_files),
            'research_docs': len(self._research_files),
            'readme_files': len(self._readme_files),
        }
        counts['total_docs'] = counts['total_md'] + counts['total_rst']
        return counts

    def _collect_size_distribution(self) -> Dict[str, Any]:
        """Collect document size statistics."""
        if not self._ssot_files:
            return {}

        sizes: List[int] = []
        for md_file in self._ssot_files:
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    line_count = sum(1 for _ in f)
                sizes.append(line_count)
            except (UnicodeDecodeError, IOError):
                continue

        if not sizes:
            return {}

        sizes.sort()
        n = len(sizes)

        return {
            'count': n,
            'total_lines': sum(sizes),
            'average': sum(sizes) / n if n > 0 else 0,
            'median': sizes[n // 2] if n > 0 else 0,
            'min': min(sizes) if sizes else 0,
            'max': max(sizes) if sizes else 0,
            'under_soft_threshold': sum(1 for s in sizes if s < SOFT_THRESHOLD),
            'soft_to_hard': sum(1 for s in sizes if SOFT_THRESHOLD <= s < HARD_THRESHOLD),
            'over_hard_threshold': sum(1 for s in sizes if s >= HARD_THRESHOLD),
        }

    def _collect_metadata_coverage(self) -> Dict[str, Any]:
        """Check metadata coverage in SSOT docs."""
        if not self._ssot_files:
            return {}

        total_docs = 0
        has_status = 0
        has_date = 0
        has_version = 0
        has_reference_map = 0

        for md_file in self._ssot_files:
            try:
                content = read_text(md_file, encoding='utf-8')
            except (UnicodeDecodeError, IOError):
                try:
                    content = read_text(md_file, encoding='utf-8-sig')
                except (UnicodeDecodeError, OSError):
                    continue

            total_docs += 1
            if re.search(r'^\s*-\s*\*\*Status\*\*:', content, re.MULTILINE | re.IGNORECASE):
                has_status += 1
            if re.search(
                r'^\s*-\s*\*\*(Date|Last Updated)\*\*:', content, re.MULTILINE | re.IGNORECASE
            ):
                has_date += 1
            if re.search(r'^\s*-\s*\*\*Version\*\*:', content, re.MULTILINE | re.IGNORECASE):
                has_version += 1
            if 'Reference map:' in content:
                has_reference_map += 1

        return {
            'total_docs': total_docs,
            'has_status': has_status,
            'has_date': has_date,
            'has_version': has_version,
            'has_reference_map': has_reference_map,
            'status_coverage_pct': (has_status / total_docs * 100) if total_docs > 0 else 0,
            'date_coverage_pct': (has_date / total_docs * 100) if total_docs > 0 else 0,
            'reference_map_coverage_pct': (has_reference_map / total_docs * 100)
            if total_docs > 0
            else 0,
        }

    def _collect_link_density(self) -> Dict[str, Any]:
        """Analyze link density and patterns."""
        if not self._ssot_files:
            return {}

        total_docs = 0
        total_links = 0
        internal_links = 0
        external_links = 0
        anchor_links = 0

        link_pattern = r'\[([^\]]+)\]\(([^\)]+)\)'

        for md_file in self._ssot_files:
            try:
                content = read_text(md_file, encoding='utf-8')
            except (UnicodeDecodeError, IOError):
                continue

            total_docs += 1
            matches = list(re.finditer(link_pattern, content))
            total_links += len(matches)

            for match in matches:
                url = match.group(2)
                if url.startswith(('http://', 'https://')):
                    external_links += 1
                elif url.startswith('#'):
                    anchor_links += 1
                else:
                    internal_links += 1

        return {
            'total_links': total_links,
            'internal_links': internal_links,
            'external_links': external_links,
            'anchor_links': anchor_links,
            'avg_links_per_doc': total_links / total_docs if total_docs > 0 else 0,
        }

    def _collect_heading_distribution(self) -> Dict[str, Any]:
        """Analyze heading distribution."""
        if not self._ssot_files:
            return {}

        heading_counts = defaultdict(int)
        total_headings = 0

        heading_pattern = r'^(#{1,6})\s+'

        for md_file in self._ssot_files:
            try:
                content = read_text(md_file, encoding='utf-8')
            except (UnicodeDecodeError, IOError):
                continue

            for match in re.finditer(heading_pattern, content, re.MULTILINE):
                level = len(match.group(1))
                heading_counts[f'h{level}'] += 1
                total_headings += 1

        return {
            'total_headings': total_headings,
            'by_level': dict(heading_counts),
            'avg_per_doc': total_headings / self._collect_file_counts()['ssot_docs']
            if self._collect_file_counts()['ssot_docs'] > 0
            else 0,
        }

    def _collect_largest_documents(self) -> List[Dict[str, Any]]:
        """Find largest documents."""
        if not self._ssot_files:
            return []

        docs: List[tuple] = []
        for md_file in self._ssot_files:
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    line_count = sum(1 for _ in f)
                rel_path = str(md_file.relative_to(self.docs_root))
                docs.append((rel_path, line_count))
            except (UnicodeDecodeError, IOError):
                continue

        docs.sort(key=lambda x: -x[1])
        return [{'path': path, 'lines': lines} for path, lines in docs[:20]]

    def _collect_quality_indicators(self) -> Dict[str, Any]:
        """Collect overall quality indicators."""
        size_dist = self._collect_size_distribution()
        metadata = self._collect_metadata_coverage()

        return {
            'documentation_health': 'excellent'
            if metadata.get('status_coverage_pct', 0) > HEALTH_EXCELLENT_THRESHOLD
            else 'good'
            if metadata.get('status_coverage_pct', 0) > HEALTH_GOOD_THRESHOLD
            else 'needs_improvement',
            'size_compliance_pct': (
                size_dist.get('under_soft_threshold', 0) / size_dist.get('count', 1)
            )
            * 100
            if size_dist.get('count', 0) > 0
            else 0,
            'metadata_completeness': metadata.get('status_coverage_pct', 0),
            'oversized_docs_count': size_dist.get('over_hard_threshold', 0),
        }

    def print_report(self) -> None:
        """Print human-readable metrics report."""
        if not self.metrics:
            self.collect_all()

        print('\n' + '=' * 80)
        print('DOCUMENTATION METRICS DASHBOARD')
        print('=' * 80)

        # File counts
        print('\n[FILE COUNTS]')
        print(f'  Total documents: {self.metrics["file_counts"]["total_docs"]}')
        print(f'  SSOT docs: {self.metrics["file_counts"]["ssot_docs"]}')
        print(f'  Research docs: {self.metrics["file_counts"]["research_docs"]}')
        print(f'  README files: {self.metrics["file_counts"]["readme_files"]}')

        # Size distribution
        if self.metrics['size_distribution']:
            sd = self.metrics['size_distribution']
            print('\n[SIZE DISTRIBUTION]')
            print(f'  Average: {sd["average"]:.0f} lines')
            print(f'  Median: {sd["median"]} lines')
            print(f'  Range: {sd["min"]}-{sd["max"]} lines')
            print(
                f'  < 500 lines: {sd["under_soft_threshold"]} docs ({sd["under_soft_threshold"] / sd["count"] * 100:.1f}%)'
            )
            print(
                f'  500-750 lines: {sd["soft_to_hard"]} docs ({sd["soft_to_hard"] / sd["count"] * 100:.1f}%)'
            )
            print(
                f'  > 750 lines: {sd["over_hard_threshold"]} docs ({sd["over_hard_threshold"] / sd["count"] * 100:.1f}%)'
            )

        # Metadata coverage
        if self.metrics['metadata_coverage']:
            mc = self.metrics['metadata_coverage']
            print('\n[METADATA COVERAGE]')
            print(f'  Status field: {mc["status_coverage_pct"]:.1f}%')
            print(f'  Date field: {mc["date_coverage_pct"]:.1f}%')
            print(f'  Reference map: {mc["reference_map_coverage_pct"]:.1f}%')

        # Link density
        if self.metrics['link_density']:
            ld = self.metrics['link_density']
            print('\n[LINK ANALYSIS]')
            print(f'  Total links: {ld["total_links"]}')
            print(
                f'  Internal: {ld["internal_links"]}, External: {ld["external_links"]}, Anchors: {ld["anchor_links"]}'
            )
            print(f'  Avg links per doc: {ld["avg_links_per_doc"]:.1f}')

        # Heading distribution
        if self.metrics['heading_distribution']:
            hd = self.metrics['heading_distribution']
            print('\n[HEADING DISTRIBUTION]')
            print(f'  Total headings: {hd["total_headings"]}')
            print(f'  Avg per doc: {hd["avg_per_doc"]:.1f}')
            if hd['by_level']:
                print(
                    f'  By level: H1={hd["by_level"].get("h1", 0)}, H2={hd["by_level"].get("h2", 0)}, H3={hd["by_level"].get("h3", 0)}'
                )

        # Quality indicators
        qi = self.metrics['quality_indicators']
        print('\n[QUALITY INDICATORS]')
        print(f'  Overall health: {qi["documentation_health"].upper()}')
        print(f'  Size compliance: {qi["size_compliance_pct"]:.1f}%')
        print(f'  Metadata completeness: {qi["metadata_completeness"]:.1f}%')
        print(f'  Oversized docs: {qi["oversized_docs_count"]}')

        # Top 10 largest
        if self.metrics['largest_documents']:
            print('\n[TOP 10 LARGEST DOCUMENTS]')
            for i, doc in enumerate(self.metrics['largest_documents'][:10], 1):
                print(f'  {i:2d}. {doc["lines"]:4d} lines - {doc["path"]}')


def _resolve_doc_files(
    docs_root: Path,
    paths: Optional[List[Path]],
    repo: Path,
) -> tuple[List[Path], List[Path]]:
    if not paths:
        return (
            list(docs_root.rglob('*.md')),
            list(docs_root.rglob('*.rst')),
        )
    md_files: List[Path] = []
    rst_files: List[Path] = []
    seen = set()
    for path in paths:
        if str(path).startswith('--'):
            continue
        resolved = normalize_path(path, repo)
        if resolved.is_dir():
            candidates = list(resolved.rglob('*.md')) + list(resolved.rglob('*.rst'))
        elif resolved.suffix.lower() in {'.md', '.rst'}:
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            try:
                candidate.relative_to(docs_root)
            except ValueError:
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            if candidate.suffix.lower() == '.rst':
                rst_files.append(candidate)
            else:
                md_files.append(candidate)
    return md_files, rst_files


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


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
    collector = _DocMetricsCollector(docs_root, paths=paths)
    metrics = collector.collect_all()

    if '--json' in sys.argv:
        print(json.dumps(metrics, indent=2))
    else:
        collector.print_report()

    # Optionally save metrics
    output_dir = project_root / 'var' / 'artifacts' / 'docs'
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / 'metrics.json', 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    print(f'\n[OK] Metrics saved to: {output_dir / "metrics.json"}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
