"""Tests for scripts.maintenance.update_openspec_taxonomy_overview."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_END
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_README_PATH
from di_effect_tooling.repo.openspec_taxonomy import render_live_taxonomy_overview
from scripts.maintenance import update_openspec_taxonomy_overview as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path, capability: str) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\n\n{0} purpose\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'.format(capability),
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_updates_generated_overview_block(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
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
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_registry_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 0

    content = (tmp_path / OPENSPEC_TAXONOMY_README_PATH).read_text(encoding='utf-8')
    assert '`change-lifecycle`' in content
    assert '\nold\n' not in content
    assert any('Updated OpenSpec taxonomy overview' in line for line in emitted)
