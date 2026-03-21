#!/usr/bin/env python3
"""Generate documentation metrics dashboard.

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

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_HARD_THRESHOLD
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_HEALTH_GOOD_THRESHOLD
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_LARGEST_DOC_LIMIT
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_LARGEST_REPORT_LIMIT
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_METRICS_PATH
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_RESEARCH_SUBDIR
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_SOFT_THRESHOLD
from di_effect_tooling.repo.doc_metrics_policy import DOC_METRICS_SSOT_SUBDIR
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SOFT_THRESHOLD = DOC_METRICS_SOFT_THRESHOLD
HARD_THRESHOLD = DOC_METRICS_HARD_THRESHOLD
HEALTH_EXCELLENT_THRESHOLD = DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD
HEALTH_GOOD_THRESHOLD = DOC_METRICS_HEALTH_GOOD_THRESHOLD

# ============================================================================
# Helpers
# ============================================================================


class _DocMetricsCollector:
    """Collect comprehensive documentation metrics."""

    def __init__(self, docs_root: Path, *, paths: Optional[List[Path]] = None):
        self.docs_root = docs_root
        self.ssot_root = docs_root / DOC_METRICS_SSOT_SUBDIR
        self.research_root = docs_root / DOC_METRICS_RESEARCH_SUBDIR
        self.metrics: Dict[str, Any] = {}
        root = repo_root()
        self._md_files = resolve_doc_paths(
            docs_root,
            paths=paths,
            repo_root=root,
            extensions=('.md',),
        )
        self._rst_files = resolve_doc_paths(
            docs_root,
            paths=paths,
            repo_root=root,
            extensions=('.rst',),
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
        return [
            {'path': path, 'lines': lines} for path, lines in docs[:DOC_METRICS_LARGEST_DOC_LIMIT]
        ]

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

        emit_line('\n' + '=' * 80)
        emit_line('DOCUMENTATION METRICS DASHBOARD')
        emit_line('=' * 80)

        # File counts
        emit_line('\n[FILE COUNTS]')
        emit_line(f'  Total documents: {self.metrics["file_counts"]["total_docs"]}')
        emit_line(f'  SSOT docs: {self.metrics["file_counts"]["ssot_docs"]}')
        emit_line(f'  Research docs: {self.metrics["file_counts"]["research_docs"]}')
        emit_line(f'  README files: {self.metrics["file_counts"]["readme_files"]}')

        # Size distribution
        if self.metrics['size_distribution']:
            sd = self.metrics['size_distribution']
            emit_line('\n[SIZE DISTRIBUTION]')
            emit_line(f'  Average: {sd["average"]:.0f} lines')
            emit_line(f'  Median: {sd["median"]} lines')
            emit_line(f'  Range: {sd["min"]}-{sd["max"]} lines')
            emit_line(
                f'  < {SOFT_THRESHOLD} lines: {sd["under_soft_threshold"]} docs ({sd["under_soft_threshold"] / sd["count"] * 100:.1f}%)'
            )
            emit_line(
                f'  {SOFT_THRESHOLD}-{HARD_THRESHOLD} lines: {sd["soft_to_hard"]} docs ({sd["soft_to_hard"] / sd["count"] * 100:.1f}%)'
            )
            emit_line(
                f'  > {HARD_THRESHOLD} lines: {sd["over_hard_threshold"]} docs ({sd["over_hard_threshold"] / sd["count"] * 100:.1f}%)'
            )

        # Metadata coverage
        if self.metrics['metadata_coverage']:
            mc = self.metrics['metadata_coverage']
            emit_line('\n[METADATA COVERAGE]')
            emit_line(f'  Status field: {mc["status_coverage_pct"]:.1f}%')
            emit_line(f'  Date field: {mc["date_coverage_pct"]:.1f}%')
            emit_line(f'  Reference map: {mc["reference_map_coverage_pct"]:.1f}%')

        # Link density
        if self.metrics['link_density']:
            ld = self.metrics['link_density']
            emit_line('\n[LINK ANALYSIS]')
            emit_line(f'  Total links: {ld["total_links"]}')
            emit_line(
                f'  Internal: {ld["internal_links"]}, External: {ld["external_links"]}, Anchors: {ld["anchor_links"]}'
            )
            emit_line(f'  Avg links per doc: {ld["avg_links_per_doc"]:.1f}')

        # Heading distribution
        if self.metrics['heading_distribution']:
            hd = self.metrics['heading_distribution']
            emit_line('\n[HEADING DISTRIBUTION]')
            emit_line(f'  Total headings: {hd["total_headings"]}')
            emit_line(f'  Avg per doc: {hd["avg_per_doc"]:.1f}')
            if hd['by_level']:
                emit_line(
                    f'  By level: H1={hd["by_level"].get("h1", 0)}, H2={hd["by_level"].get("h2", 0)}, H3={hd["by_level"].get("h3", 0)}'
                )

        # Quality indicators
        qi = self.metrics['quality_indicators']
        emit_line('\n[QUALITY INDICATORS]')
        emit_line(f'  Overall health: {qi["documentation_health"].upper()}')
        emit_line(f'  Size compliance: {qi["size_compliance_pct"]:.1f}%')
        emit_line(f'  Metadata completeness: {qi["metadata_completeness"]:.1f}%')
        emit_line(f'  Oversized docs: {qi["oversized_docs_count"]}')

        # Top 10 largest
        if self.metrics['largest_documents']:
            emit_line('\n[TOP 10 LARGEST DOCUMENTS]')
            for i, doc in enumerate(
                self.metrics['largest_documents'][:DOC_METRICS_LARGEST_REPORT_LIMIT], 1
            ):
                emit_line(f'  {i:2d}. {doc["lines"]:4d} lines - {doc["path"]}')


def _is_under(path: Path, root: Path) -> bool:
    """Return True when a path is nested under root."""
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
        emit_line(f'ERROR: docs/ directory not found at {docs_root}')
        return 1

    paths = [Path(item) for item in sys.argv[1:] if not item.startswith('--')]
    collector = _DocMetricsCollector(docs_root, paths=paths)
    metrics = collector.collect_all()

    if '--json' in sys.argv:
        emit_line(json.dumps(metrics, indent=2))
    else:
        collector.print_report()

    # Optionally save metrics
    metrics_path = project_root / DOC_METRICS_METRICS_PATH
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    emit_line(f'\n[OK] Metrics saved to: {metrics_path}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
