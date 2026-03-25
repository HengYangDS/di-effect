"""Tests for scripts.maintenance.update_openspec_taxonomy_overview."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_END
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_README_PATH
from scripts.maintenance import update_openspec_taxonomy_overview as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path, capability: str, subcapability: str) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'design.md',
        '# Boundary\n\n## Role\nx\n\n---\n\n## Primary Invariant\n{0} invariant\n\n---\n\n'
        '## Routing Question\n{0} question?\n\n---\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `{1}` | x | y |\n\n---\n\n'
        '## Excludes\nx\n\n---\n\n## Promotion Guidance\nx\n\n---\n\n## Merge Guidance\nx\n'.format(
            capability,
            subcapability,
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_updates_generated_overview_block(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'governance', 'taxonomy-governance')
    _write(
        tmp_path / OPENSPEC_TAXONOMY_README_PATH,
        '# Specs\n\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
        + '\nold\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_END
        + '\n',
    )
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    assert module.main() == 0

    content = (tmp_path / OPENSPEC_TAXONOMY_README_PATH).read_text(encoding='utf-8')
    assert '`governance`' in content
    assert 'old' not in content
    assert any('Updated OpenSpec taxonomy overview' in line for line in emitted)
