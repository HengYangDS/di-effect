"""Tests for scripts.maintenance.update_openspec_taxonomy_overview."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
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
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '[meta]\nversion = 1\n\n'
        '[families.spec-governance]\n'
        'description = "Capabilities that govern OpenSpec lifecycle authority."\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'capability.toml',
        'family = "spec-governance"\n'
        'owner_object = "openspec-change-folders"\n'
        'primary_invariant = "change state transition and active-to-archive semantics"\n'
        'routing_question = "Is the change about when a change is required?"\n'
        'decision_axes = ["lifecycle", "surface", "consumer", "authority"]\n'
        'aliases = []\n\n'
        '[recommended_facets]\n'
        'lifecycle = ["authoring"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\n\n{0} purpose\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'.format(capability),
    )


def _require_mdformat_runtime(tmp_path: Path) -> None:
    probe = tmp_path / 'docs' / '_probe.md'
    try:
        format_markdown(
            probe,
            '# Probe\n',
            config_dir=resolve_mdformat_config_dir(tmp_path),
        )
    except RuntimeError as exc:
        pytest.skip('mdformat runtime unavailable: {0}'.format(exc))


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
        lambda root, require_profile_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 0

    content = (tmp_path / OPENSPEC_TAXONOMY_README_PATH).read_text(encoding='utf-8')
    assert '`change-lifecycle`' in content
    assert '\nold\n' not in content
    assert any('Updated OpenSpec taxonomy overview' in line for line in emitted)


def test_main_writes_mdformat_stable_overview(tmp_path, monkeypatch):
    _require_mdformat_runtime(tmp_path)
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write(
        tmp_path / OPENSPEC_TAXONOMY_README_PATH,
        '# Specs\n\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
        + '\nold\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_END
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', lambda _line: None)
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 0

    readme_path = tmp_path / OPENSPEC_TAXONOMY_README_PATH
    content = readme_path.read_text(encoding='utf-8')
    assert (
        format_markdown(
            readme_path,
            content,
            config_dir=resolve_mdformat_config_dir(tmp_path),
        )
        == content
    )
