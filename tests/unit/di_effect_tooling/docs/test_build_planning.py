"""Tests for ``di_effect_tooling.docs.build.planning``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.build.planning import build_docs_build_steps

# ============================================================================
# Tests
# ============================================================================


def test_build_docs_build_steps_use_public_sync_and_sphinx_commands(tmp_path: Path) -> None:
    steps = build_docs_build_steps(
        builder='html',
        source_dir=tmp_path / 'docs',
        output_dir=tmp_path / 'var' / 'artifacts' / 'docs' / 'html',
        doctree_dir=tmp_path / 'var' / 'tmp' / 'docs' / 'doctrees',
        copy_source=True,
        include_ssot_counts=True,
    )

    assert steps[0]['command'] == ['di-effect', 'docs', 'sync', 'design-doc-counts']
    assert steps[1]['command'][1:4] == ['-m', 'sphinx', '-b']
