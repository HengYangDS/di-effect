"""Tests for scripts.checks.check_openspec_taxonomy_overview."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_OVERVIEW_END
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_README_PATH
from di_effect_tooling.repo.openspec_taxonomy import render_live_taxonomy_overview
from scripts.checks import check_openspec_taxonomy_overview as module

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


def _write_readme(tmp_path: Path, body: str) -> None:
    _write(
        tmp_path / OPENSPEC_TAXONOMY_README_PATH,
        '# Specs\n\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_BEGIN
        + '\n'
        + body.rstrip()
        + '\n'
        + OPENSPEC_TAXONOMY_OVERVIEW_END
        + '\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_passes_when_overview_matches(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_readme(tmp_path, render_live_taxonomy_overview(tmp_path))
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_registry_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 0
    assert any('check passed' in line for line in emitted)


def test_collect_issues_reports_missing_markers(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write(tmp_path / OPENSPEC_TAXONOMY_README_PATH, '# Specs\n')
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_registry_alignment=True: render_live_taxonomy_overview(root),
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('missing generated taxonomy overview markers' in issue for issue in issues)


def test_main_fails_when_overview_drifts(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_readme(tmp_path, '| Capability | stale |\n')
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_registry_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 1
    assert any('out of sync' in line for line in emitted)
    assert any(module.SYNC_HINT in line for line in emitted)
