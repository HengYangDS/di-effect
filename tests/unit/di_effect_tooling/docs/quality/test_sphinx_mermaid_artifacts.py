"""Tests for Sphinx Mermaid published-artifact validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.quality.sphinx_mermaid_artifacts as module

# ============================================================================
# Private Helpers
# ============================================================================


def _write_html(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_scan_succeeds_when_html_references_static_mermaid_svg(tmp_path: Path) -> None:
    html_root = tmp_path / 'var/artifacts/docs/html'
    _write_html(html_root / 'index.html', '<img src="_images/mermaid-abc123.svg" alt="">')

    summary = module.scan_sphinx_mermaid_artifacts(tmp_path, html_root=html_root)

    assert summary.html_file_count == 1
    assert summary.svg_reference_count == 1
    assert summary.findings == ()


def test_scan_fails_when_raw_mermaid_block_reaches_html(tmp_path: Path) -> None:
    html_root = tmp_path / 'var/artifacts/docs/html'
    _write_html(
        html_root / 'guide.html',
        '<html>\n<pre class="mermaid">flowchart LR\nA-->B</pre>\n</html>',
    )

    summary = module.scan_sphinx_mermaid_artifacts(tmp_path, html_root=html_root)

    assert summary.html_file_count == 1
    assert any('raw Mermaid block leaked' in finding for finding in summary.findings)


def test_scan_fails_when_html_references_mermaid_runtime(tmp_path: Path) -> None:
    html_root = tmp_path / 'var/artifacts/docs/html'
    _write_html(
        html_root / 'guide.html',
        '<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>',
    )

    summary = module.scan_sphinx_mermaid_artifacts(tmp_path, html_root=html_root)

    assert any('forbidden Mermaid runtime reference' in finding for finding in summary.findings)
    assert any('cdn.jsdelivr.net/npm/mermaid' in finding for finding in summary.findings)


def test_scan_fails_when_required_svg_reference_is_missing(tmp_path: Path) -> None:
    html_root = tmp_path / 'var/artifacts/docs/html'
    _write_html(html_root / 'index.html', '<html><body>No diagrams.</body></html>')

    summary = module.scan_sphinx_mermaid_artifacts(tmp_path, html_root=html_root)

    assert summary.svg_reference_count == 0
    assert summary.findings == ('var/artifacts/docs/html: no mermaid-*.svg references found',)


def test_scan_allows_missing_svg_reference_when_not_required(tmp_path: Path) -> None:
    html_root = tmp_path / 'var/artifacts/docs/html'
    _write_html(html_root / 'index.html', '<html><body>No diagrams.</body></html>')

    summary = module.scan_sphinx_mermaid_artifacts(
        tmp_path,
        html_root=html_root,
        require_svg=False,
    )

    assert summary.findings == ()


def test_scan_fails_when_html_root_is_missing(tmp_path: Path) -> None:
    summary = module.scan_sphinx_mermaid_artifacts(
        tmp_path,
        html_root=tmp_path / 'var/artifacts/docs/html',
    )

    assert summary.findings == ('var/artifacts/docs/html: missing HTML output directory',)
