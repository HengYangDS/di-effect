"""Tests for di_effect_tooling.repo.openspec_archive_outcome."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_archive_outcome as module  # noqa: PLR0402

# ============================================================================
# Helpers
# ============================================================================


def _write_archive_tasks(archive_dir, *, state='archived', progress='1/1 completed'):
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: {0}'.format(state),
                '- Progress: {0}'.format(progress),
                '- Last Updated: 2026-03-25',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_archive_wrapper_command_renders_yes_and_skip_specs():
    assert module.build_archive_wrapper_command(
        ' demo ',
        yes=True,
        force_skip_specs=True,
    ) == ('python -m scripts.maintenance.archive_openspec_change demo --yes --skip-specs')


def test_classify_archive_failure_returns_none_after_state_change():
    assert (
        module.classify_archive_failure(
            returncode=0,
            stdout="Change 'demo' archived as '2026-03-25-demo'.\n",
            stderr='',
            active_change_still_exists=False,
        )
        is None
    )


def test_classify_archive_failure_detects_spec_patch_drift():
    assert (
        module.classify_archive_failure(
            returncode=0,
            stdout=(
                'Specs to update:\n'
                'openspec-validation MODIFIED failed for header '
                '"### Requirement: Example" - not found\n'
                'Aborted. No files were changed.\n'
            ),
            stderr='',
            active_change_still_exists=True,
        )
        == 'spec_patch_drift'
    )


def test_render_archive_failure_lines_include_retry_command():
    assert module.render_archive_failure_lines(
        'spec_patch_drift',
        retry_command='python -m scripts.maintenance.archive_openspec_change demo --yes --skip-specs',
    ) == (
        'OpenSpec archive likely aborted while patching live specs; delta requirement headers do not match the current live spec.',
        'If live specs are already synchronized elsewhere, rerun archive with --skip-specs: python -m scripts.maintenance.archive_openspec_change demo --yes --skip-specs',
        'OpenSpec archive failed before repo-local cleanup.',
    )


def test_resolve_archived_change_dir_uses_stdout_folder(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)

    assert (
        module.resolve_archived_change_dir(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == archive_dir
    )


def test_resolve_archived_change_dir_falls_back_to_latest_matching_folder(tmp_path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    older_dir = archive_root / '2026-03-24-demo'
    newer_dir = archive_root / '2026-03-25-demo'
    older_dir.mkdir(parents=True, exist_ok=True)
    newer_dir.mkdir(parents=True, exist_ok=True)

    assert module.resolve_archived_change_dir(tmp_path, 'demo', '') == newer_dir


def test_verify_archive_postconditions_reports_missing_archive_dir(tmp_path):
    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == 'missing_archive_dir'
    )


def test_verify_archive_postconditions_reports_missing_archive_tasks(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)

    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == 'missing_archive_tasks'
    )


def test_verify_archive_postconditions_reports_unarchived_tasks(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    _write_archive_tasks(archive_dir, state='active')

    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == 'archive_tasks_not_archived'
    )


def test_verify_archive_postconditions_reports_missing_progress(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Last Updated: 2026-03-25',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == 'archive_tasks_missing_progress'
    )


def test_verify_archive_postconditions_reports_incomplete_progress(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    _write_archive_tasks(archive_dir, progress='1/2 completed')

    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        == 'archive_tasks_incomplete'
    )


def test_verify_archive_postconditions_succeeds_for_archived_complete_tasks(tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    _write_archive_tasks(archive_dir, progress='2/2 completed')

    assert (
        module.verify_archive_postconditions(
            tmp_path,
            'demo',
            "Change 'demo' archived as '2026-03-25-demo'.\n",
        )
        is None
    )


def test_render_archive_postcondition_failure_returns_expected_message():
    assert (
        module.render_archive_postcondition_failure('archive_tasks_incomplete')
        == 'Archive postcondition failed: archive tasks.md is not fully completed.'
    )
