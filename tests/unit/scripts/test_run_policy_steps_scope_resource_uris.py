"""Tests for run_policy resource URI scoping."""

# ============================================================================
# Imports
# ============================================================================

import sys

from scripts.run import run_policy
from scripts.run.policy import change_flags as policy_change_flags

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_scope_resource_uris_even_when_checker_changes(tmp_path):
    doc_path = tmp_path / 'docs' / 'guide.md'
    checker_path = tmp_path / 'scripts' / 'checks' / 'check_resource_uris.py'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    checker_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    checker_path.write_text('print("ok")\n', encoding='utf-8')
    changed_files = ['docs/guide.md', 'scripts/checks/check_resource_uris.py']
    flags = policy_change_flags.build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags.resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder.build_policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )

    assert {step['label']: step for step in steps}['Check resource URIs']['command'] == [
        sys.executable,
        'scripts/checks/check_resource_uris.py',
        'docs/guide.md',
        'scripts/checks/check_resource_uris.py',
    ]


def test_policy_steps_keep_full_scope_for_policy_sensitive_resource_uri_changes(tmp_path):
    doc_path = tmp_path / 'docs' / 'guide.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    changed_files = ['.config/tooling/repo/resource_rules.toml', 'docs/guide.md']
    flags = policy_change_flags.build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags.resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder.build_policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )

    assert {step['label']: step for step in steps}['Check resource URIs']['command'] == [
        sys.executable,
        'scripts/checks/check_resource_uris.py',
    ]

