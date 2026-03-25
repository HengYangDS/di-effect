"""Tests for scripts.docs.generate_ssot_views."""

# ============================================================================
# Imports
# ============================================================================

from scripts.docs import generate_ssot_views

# ============================================================================
# Tests
# ============================================================================


def test_render_registry_md_uses_current_governance_links():
    content = generate_ssot_views._render_registry_md(  # noqa: SLF001
        documents=[],
        domains=[{'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}],
    )

    assert '[`docs/_meta/registry.toml`](../_meta/registry.toml)' in content
    assert '[`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)' in content
    assert '[`docs/_meta/redirects.toml`](../_meta/redirects.toml)' in content
    assert 'docs/ssot' not in content
