"""Tests for OpenSpec taxonomy command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.cli.taxonomy.check as check_module
import di_effect_tooling.repo.openspec_spec.cli.taxonomy.sync as sync_module
import di_effect_tooling.repo.openspec_spec.sources.taxonomy.control as control_module
import di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering as rendering_module
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_OVERVIEW_END,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_README_PATH,
)
from tests._toml import write_toml_mapping_text_file
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write_taxonomy_readme(root: Path, body: str) -> Path:
    readme_path = root / OPENSPEC_TAXONOMY_README_PATH
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text(
        '\n'.join(
            [
                '# Specs',
                '',
                OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
                '',
                body,
                '',
                OPENSPEC_TAXONOMY_OVERVIEW_END,
                '',
            ]
        ),
        encoding='utf-8',
    )
    return readme_path


# ============================================================================
# Tests
# ============================================================================


def test_taxonomy_check_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_mapping_text_file(config_path, '[local]\n')

    monkeypatch.setattr(check_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(check_module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert (
        check_module.main(
            [
                '--config',
                str(config_path),
                '--config-section',
                'local',
                '--log-json',
            ]
        )
        == 17
    )
    assert calls == {
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_TAXONOMY_CHECK_REEXEC',
    }


def test_taxonomy_check_main_runs_declared_issue_check_with_sync_hint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}

    monkeypatch.setattr(check_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_module,
        'maybe_reexec_module_in_host_env',
        lambda module_name, argv, *, root, reexec_env, env=None: None,
    )

    declared = check_module._CHECK  # noqa: SLF001
    assert declared.title == 'OpenSpec taxonomy overview'
    assert declared.hint == 'run di-effect repo openspec taxonomy sync'
    assert declared.collect_issues is check_module.collect_taxonomy_overview_issues
    assert declared.resolve_root is not None

    class _FakeCheck:
        def run(self, argv: object = None, *, usage: object = None) -> int:
            calls['argv'] = argv
            calls['usage'] = usage
            return 11

    monkeypatch.setattr(check_module, '_CHECK', _FakeCheck())

    assert check_module.main([]) == 11
    assert calls == {'argv': (), 'usage': None}


def test_collect_taxonomy_overview_issues_detects_drift(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_taxonomy_readme(tmp_path, 'stale overview')
    monkeypatch.setattr(
        control_module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: 'fresh overview',
    )

    assert control_module.collect_taxonomy_overview_issues(tmp_path) == [
        'openspec/specs/README.md generated taxonomy overview is out of sync with live capability specs.'
    ]


def test_sync_taxonomy_overview_updates_published_block(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    readme_path = _write_taxonomy_readme(tmp_path, 'stale overview')
    monkeypatch.setattr(
        control_module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: 'fresh overview',
    )

    assert control_module.sync_taxonomy_overview(tmp_path) is True
    assert 'fresh overview' in readme_path.read_text(encoding='utf-8')


def test_sync_taxonomy_overview_returns_false_when_already_current(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_taxonomy_readme(tmp_path, 'fresh overview')
    monkeypatch.setattr(
        control_module,
        'render_live_taxonomy_overview',
        lambda root, require_profile_alignment=True: 'fresh overview',
    )

    assert control_module.sync_taxonomy_overview(tmp_path) is False


def test_taxonomy_coordinate_model_is_rendered_as_derived_classification() -> None:
    lines = rendering_module._coordinate_model_lines()  # noqa: SLF001

    assert '`subject_kind`' in '\n'.join(lines)
    assert '`rail`' in '\n'.join(lines)
    assert '`lifecycle_stage`' in '\n'.join(lines)
    assert '`evidence_state`' in '\n'.join(lines)
    assert 'do not replace live' in lines[0]


def test_taxonomy_sync_main_reports_update_and_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sync_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_module,
        'maybe_reexec_module_in_host_env',
        lambda module_name, argv, *, root, reexec_env, env=None: None,
    )
    messages = capture_emit_lines(monkeypatch, sync_module)
    monkeypatch.setattr(sync_module, 'sync_taxonomy_overview', lambda root: True)

    assert sync_module.main([]) == 0
    assert messages == ['Updated OpenSpec taxonomy overview: openspec/specs/README.md']

    messages.clear()
    monkeypatch.setattr(
        sync_module,
        'sync_taxonomy_overview',
        lambda root: (_ for _ in ()).throw(ValueError('broken taxonomy')),
    )

    assert sync_module.main([]) == 1
    assert messages == ['broken taxonomy']
