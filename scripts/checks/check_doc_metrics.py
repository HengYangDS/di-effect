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

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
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
        self.project_root = root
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
                rel_path = md_file.relative_to(self.project_root).as_posix()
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

    def render_human_report(self, *, metrics_path: str) -> str:
        """Render one structured human-facing metrics report."""
        if not self.metrics:
            self.collect_all()

        file_counts = self.metrics['file_counts']
        size_distribution = self.metrics['size_distribution']
        metadata = self.metrics['metadata_coverage']
        link_density = self.metrics['link_density']
        heading_distribution = self.metrics['heading_distribution']
        quality = self.metrics['quality_indicators']
        sections = [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'generated'),
                    ('Metrics file', metrics_path),
                    ('Total documents', file_counts.get('total_docs', 0)),
                    ('SSOT docs', file_counts.get('ssot_docs', 0)),
                    ('Research docs', file_counts.get('research_docs', 0)),
                    ('README files', file_counts.get('readme_files', 0)),
                    ('Documentation health', quality.get('documentation_health', '-')),
                    ('Oversized docs', quality.get('oversized_docs_count', 0)),
                ],
            ),
            render_section(
                'File counts',
                rows=[
                    ('Markdown files', file_counts.get('total_md', 0)),
                    ('reStructuredText files', file_counts.get('total_rst', 0)),
                    ('SSOT docs', file_counts.get('ssot_docs', 0)),
                    ('Research docs', file_counts.get('research_docs', 0)),
                    ('README files', file_counts.get('readme_files', 0)),
                ],
            ),
        ]
        if size_distribution:
            count = size_distribution.get('count', 0) or 1
            sections.append(
                render_section(
                    'Size distribution',
                    rows=[
                        ('Documents measured', size_distribution.get('count', 0)),
                        ('Total lines', size_distribution.get('total_lines', 0)),
                        ('Average', '{0:.1f} lines'.format(size_distribution.get('average', 0))),
                        ('Median', '{0} lines'.format(size_distribution.get('median', 0))),
                        (
                            'Range',
                            '{0}-{1} lines'.format(
                                size_distribution.get('min', 0),
                                size_distribution.get('max', 0),
                            ),
                        ),
                        (
                            'Under soft threshold',
                            '{0} docs ({1:.1f}%)'.format(
                                size_distribution.get('under_soft_threshold', 0),
                                size_distribution.get('under_soft_threshold', 0) / count * 100,
                            ),
                        ),
                        (
                            'Soft to hard threshold',
                            '{0} docs ({1:.1f}%)'.format(
                                size_distribution.get('soft_to_hard', 0),
                                size_distribution.get('soft_to_hard', 0) / count * 100,
                            ),
                        ),
                        (
                            'Over hard threshold',
                            '{0} docs ({1:.1f}%)'.format(
                                size_distribution.get('over_hard_threshold', 0),
                                size_distribution.get('over_hard_threshold', 0) / count * 100,
                            ),
                        ),
                    ],
                )
            )
        if metadata:
            sections.append(
                render_section(
                    'Metadata coverage',
                    rows=[
                        ('Documents checked', metadata.get('total_docs', 0)),
                        (
                            'Status field',
                            '{0}/{1} ({2:.1f}%)'.format(
                                metadata.get('has_status', 0),
                                metadata.get('total_docs', 0),
                                metadata.get('status_coverage_pct', 0),
                            ),
                        ),
                        (
                            'Date field',
                            '{0}/{1} ({2:.1f}%)'.format(
                                metadata.get('has_date', 0),
                                metadata.get('total_docs', 0),
                                metadata.get('date_coverage_pct', 0),
                            ),
                        ),
                        (
                            'Version field',
                            '{0}/{1}'.format(
                                metadata.get('has_version', 0),
                                metadata.get('total_docs', 0),
                            ),
                        ),
                        (
                            'Reference map',
                            '{0}/{1} ({2:.1f}%)'.format(
                                metadata.get('has_reference_map', 0),
                                metadata.get('total_docs', 0),
                                metadata.get('reference_map_coverage_pct', 0),
                            ),
                        ),
                    ],
                )
            )
        if link_density:
            sections.append(
                render_section(
                    'Link analysis',
                    rows=[
                        ('Total links', link_density.get('total_links', 0)),
                        ('Internal links', link_density.get('internal_links', 0)),
                        ('External links', link_density.get('external_links', 0)),
                        ('Anchor links', link_density.get('anchor_links', 0)),
                        (
                            'Average links per doc',
                            '{0:.1f}'.format(link_density.get('avg_links_per_doc', 0)),
                        ),
                    ],
                )
            )
        if heading_distribution:
            sections.append(
                render_section(
                    'Heading distribution',
                    rows=[
                        ('Total headings', heading_distribution.get('total_headings', 0)),
                        (
                            'Average headings per doc',
                            '{0:.1f}'.format(heading_distribution.get('avg_per_doc', 0)),
                        ),
                    ],
                    bullets=[
                        '{0}: {1}'.format(level.upper(), count)
                        for level, count in sorted(heading_distribution.get('by_level', {}).items())
                    ],
                )
            )
        sections.append(
            render_section(
                'Quality indicators',
                rows=[
                    ('Overall health', quality.get('documentation_health', '-')),
                    (
                        'Size compliance',
                        '{0:.1f}%'.format(quality.get('size_compliance_pct', 0)),
                    ),
                    (
                        'Metadata completeness',
                        '{0:.1f}%'.format(quality.get('metadata_completeness', 0)),
                    ),
                    ('Oversized docs', quality.get('oversized_docs_count', 0)),
                ],
            )
        )
        if self.metrics['largest_documents']:
            sections.append(
                render_section(
                    'Largest documents',
                    bullets=[
                        '{0} ({1} lines)'.format(doc['path'], doc['lines'])
                        for doc in self.metrics['largest_documents'][
                            :DOC_METRICS_LARGEST_REPORT_LIMIT
                        ]
                    ],
                )
            )
        sections.append(
            render_section(
                'Hint',
                bullets=[
                    'use --json when a machine consumer needs a pure JSON payload from this command'
                ],
            )
        )
        return render_report('Documentation metrics', sections)


def _is_under(path: Path, root: Path) -> bool:
    """Return True when a path is nested under root."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _write_metrics(path: Path, metrics: Dict[str, Any]) -> None:
    """Persist metrics JSON using stable formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        json.dump(metrics, handle, indent=2, ensure_ascii=True, sort_keys=True)
        handle.write('\n')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Main entry point."""
    project_root = repo_root()
    docs_root = project_root / 'docs'
    docs_label = format_path(docs_root, project_root)

    if not docs_root.exists():
        emit_check_error('Doc metrics', reason='docs directory not found: {0}'.format(docs_label))
        return 2

    paths = [Path(item) for item in sys.argv[1:] if not item.startswith('--')]
    collector = _DocMetricsCollector(docs_root, paths=paths)
    metrics = collector.collect_all()
    metrics_path = project_root / DOC_METRICS_METRICS_PATH
    metrics_path_label = format_path(metrics_path, project_root)
    try:
        _write_metrics(metrics_path, metrics)
    except OSError as exc:
        emit_check_error(
            'Doc metrics',
            reason='failed to write metrics file {0}: {1}'.format(metrics_path_label, exc),
        )
        return 2

    if '--json' in sys.argv:
        emit_line(json.dumps(metrics, indent=2, ensure_ascii=True, sort_keys=True))
    else:
        emit_report(collector.render_human_report(metrics_path=metrics_path_label))
        emit_check_success('Doc metrics', detail='saved metrics to {0}'.format(metrics_path_label))

    return 0


if __name__ == '__main__':
    sys.exit(main())
