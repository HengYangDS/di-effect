"""Sphinx Mermaid published-artifact validation.

Responsibility: verify built Sphinx HTML uses static Mermaid SVG artifacts.
Usage: invoked by ``di-effect docs check quality sphinx-mermaid-artifacts``.
Boundary: read-only scan of built HTML output; does not build or mutate docs artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.paths import normalize_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Sphinx Mermaid artifacts'
DEFAULT_HTML_ROOT = Path(DOCS_ARTIFACTS.html_dir)
_MERMAID_SVG_REF_RE = re.compile(r'mermaid-[^"\'<>\s]+\.svg')
_RAW_MERMAID_PATTERNS = (
    '<pre class="mermaid"',
    "<pre class='mermaid'",
    'class="mermaid"',
    "class='mermaid'",
)
_FORBIDDEN_RUNTIME_PATTERNS = (
    'cdn.jsdelivr.net/npm/mermaid',
    'unpkg.com/mermaid',
    'mermaid.min.js',
    'mermaid.esm',
)


@frozen
class _SphinxMermaidArtifactScan:
    """Result of scanning one built Sphinx HTML tree."""

    html_file_count: int
    svg_reference_count: int
    findings: tuple[str, ...]


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    root = repo_root()
    html_root = normalize_path(
        Path(str(getattr(args, 'html_root', DEFAULT_HTML_ROOT) or DEFAULT_HTML_ROOT)),
        root,
    )
    summary = scan_sphinx_mermaid_artifacts(
        root,
        html_root=html_root,
        require_svg=bool(getattr(args, 'require_svg', True)),
    )
    return emit_findings(
        CHECK_TITLE,
        summary.findings,
        success_detail=(
            f'{summary.html_file_count} HTML file(s) scanned; '
            f'{summary.svg_reference_count} Mermaid SVG reference(s) found'
        ),
        hint='Run `di-effect docs build --builder html --output-dir var/artifacts/docs/html`.',
    )


def scan_sphinx_mermaid_artifacts(
    root: Path,
    *,
    html_root: Path = DEFAULT_HTML_ROOT,
    require_svg: bool = True,
) -> _SphinxMermaidArtifactScan:
    """Return published Mermaid artifact findings for one built Sphinx HTML tree."""
    resolved_html_root = normalize_path(html_root, root)
    if not resolved_html_root.exists():
        return _SphinxMermaidArtifactScan(
            html_file_count=0,
            svg_reference_count=0,
            findings=(f'{_display_path(resolved_html_root, root)}: missing HTML output directory',),
        )
    if not resolved_html_root.is_dir():
        return _SphinxMermaidArtifactScan(
            html_file_count=0,
            svg_reference_count=0,
            findings=(f'{_display_path(resolved_html_root, root)}: not a directory',),
        )

    html_files = tuple(sorted(resolved_html_root.rglob('*.html')))
    findings: list[str] = []
    svg_reference_count = 0
    if not html_files:
        findings.append(f'{_display_path(resolved_html_root, root)}: no HTML files found')

    for path in html_files:
        try:
            content = read_text(path, encoding='utf-8')
        except OSError as exc:
            findings.append(f'{_display_path(path, root)}: unable to read HTML: {exc}')
            continue
        svg_reference_count += len(_MERMAID_SVG_REF_RE.findall(content))
        findings.extend(_raw_mermaid_findings(path, root, content))
        findings.extend(_runtime_script_findings(path, root, content))

    if require_svg and html_files and svg_reference_count == 0:
        findings.append(
            f'{_display_path(resolved_html_root, root)}: no mermaid-*.svg references found'
        )
    return _SphinxMermaidArtifactScan(
        html_file_count=len(html_files),
        svg_reference_count=svg_reference_count,
        findings=tuple(findings),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _raw_mermaid_findings(path: Path, root: Path, content: str) -> list[str]:
    findings: list[str] = []
    for pattern in _RAW_MERMAID_PATTERNS:
        index = content.find(pattern)
        if index == -1:
            continue
        findings.append(
            f'{_display_path(path, root)}:{_line_number(content, index)}: '
            f'raw Mermaid block leaked into published HTML'
        )
        break
    return findings


def _runtime_script_findings(path: Path, root: Path, content: str) -> list[str]:
    findings: list[str] = []
    for pattern in _FORBIDDEN_RUNTIME_PATTERNS:
        index = content.find(pattern)
        if index == -1:
            continue
        findings.append(
            f'{_display_path(path, root)}:{_line_number(content, index)}: '
            f'forbidden Mermaid runtime reference `{pattern}`'
        )
    return findings


def _line_number(content: str, index: int) -> int:
    return content.count('\n', 0, index) + 1


def _display_path(path: Path, root: Path) -> str:
    return format_path(path, root, resolve=True, fallback_unresolved=True)
