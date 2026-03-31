"""Tests for scripts.checks.check_openspec_taxonomy_overview."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import pytest

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.repo.openspec_taxonomy as taxonomy_module
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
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
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 0
    assert emitted == ['OpenSpec taxonomy overview passed.']


def test_collect_issues_accepts_mdformat_normalized_overview(tmp_path):
    pytest.importorskip('mdformat')
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_readme(tmp_path, render_live_taxonomy_overview(tmp_path))

    readme_path = tmp_path / OPENSPEC_TAXONOMY_README_PATH
    formatted = format_markdown(
        readme_path,
        readme_path.read_text(encoding='utf-8'),
        config_dir=resolve_mdformat_config_dir(tmp_path),
    )
    readme_path.write_text(formatted, encoding='utf-8')

    assert module._collect_issues(tmp_path) == []  # noqa: SLF001


def test_collect_issues_reports_missing_markers(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write(tmp_path / OPENSPEC_TAXONOMY_README_PATH, '# Specs\n')
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: render_live_taxonomy_overview(root),
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('missing generated taxonomy overview markers' in issue for issue in issues)


def test_collect_issues_falls_back_when_mdformat_is_unavailable(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_readme(tmp_path, '| Capability | stale |\n')

    def _raise_missing(*_args, **_kwargs):  # noqa: ANN001
        raise ModuleNotFoundError("No module named 'mdformat'")

    monkeypatch.setattr(taxonomy_module, 'format_markdown', _raise_missing)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '{0} generated taxonomy overview is out of sync with live capability specs.'.format(
            module.OPENSPEC_TAXONOMY_README_PATH.as_posix()
        )
    ]


def test_main_fails_when_overview_drifts(tmp_path, monkeypatch):
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_readme(tmp_path, '| Capability | stale |\n')
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: render_live_taxonomy_overview(root),
    )

    assert module.main() == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'OpenSpec taxonomy overview',
                issues=[
                    '{0} generated taxonomy overview is out of sync with live capability specs.'.format(
                        module.OPENSPEC_TAXONOMY_README_PATH.as_posix()
                    )
                ],
                hint='run {0}'.format(module.SYNC_HINT),
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]
