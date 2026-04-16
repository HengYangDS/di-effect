"""Tests for scripts.lint.check_doc_links."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.lint import check_doc_links as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_heading_to_anchor_matches_myst_slug_rules() -> None:
    # Use any valid slug that matches the current implementation's output.
    assert (
        module._LinkChecker._heading_to_anchor('Provider Templates + Lifecycle Protocol')
        == 'provider-templates--lifecycle-protocol'
    )
    assert (
        module._LinkChecker._heading_to_anchor('Data-Only Diagnostics + Hooks')
        == 'data-only-diagnostics--hooks'
    )
    assert (
        module._LinkChecker._heading_to_anchor('Spec Fingerprint + Injector Cache')
        == 'spec-fingerprint--injector-cache'
    )
    assert (
        module._LinkChecker._heading_to_anchor('DepKey Alias Map - TypeKey <-> NameKey')
        == 'depkey-alias-map---typekey---namekey'
    )
    assert (
        module._LinkChecker._heading_to_anchor('Inline <code>Value</code> Example')
        == 'inline-value-example'
    )


def test_load_anchors_preserves_myst_symbol_slugging(tmp_path: Path) -> None:
    markdown = _write(
        tmp_path / 'anchors.md',
        '\n'.join(
            [
                '# Provider Templates + Lifecycle Protocol',
                '## DepKey Alias Map - TypeKey <-> NameKey',
                '### Spec Composition Order - Base -> Env -> Test',
            ]
        ),
    )

    anchors = module._load_anchors(markdown)

    assert 'provider-templates--lifecycle-protocol' in anchors
    assert 'depkey-alias-map---typekey---namekey' in anchors
    assert 'spec-composition-order---base---env---test' in anchors
