"""Tests for command-literal inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_command_literal_scope_paths_filters_to_supported_suffixes(tmp_path: Path) -> None:
    py_file = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'checks'
        / 'demo.py'
    )
    txt_file = py_file.with_name('notes.txt')
    py_file.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("print('ok')\n", encoding='utf-8')
    txt_file.write_text('not in supported suffixes\n', encoding='utf-8')

    resolved, notice = module.resolve_command_literal_scope_paths(
        tmp_path,
        explicit_paths=(py_file.as_posix(), txt_file.as_posix()),
        changed_only=False,
        base=None,
        head=None,
    )

    assert notice is None
    assert resolved == (py_file.resolve(),)


def test_resolve_command_literal_scope_paths_excludes_runtime_artifacts(
    tmp_path: Path,
) -> None:
    source_file = tmp_path / 'docs' / 'guide.md'
    runtime_file = tmp_path / 'var' / 'artifacts' / 'generated.md'
    source_file.parent.mkdir(parents=True)
    runtime_file.parent.mkdir(parents=True)
    source_file.write_text('No command literals here.\n', encoding='utf-8')
    runtime_file.write_text('di-effect policy run\n', encoding='utf-8')

    resolved, notice = module.resolve_command_literal_scope_paths(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert notice is None
    assert source_file.resolve() in resolved
    assert runtime_file.resolve() not in resolved


def test_resolve_command_literal_scope_paths_includes_exact_suffixless_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'justfile'
    path.write_text('check:\n    di-effect policy run\n', encoding='utf-8')

    resolved, notice = module.resolve_command_literal_scope_paths(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert notice is None
    assert resolved == (path.resolve(),)


def test_resolve_command_literal_scope_paths_uses_changed_only_git_scope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'checks'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')

    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda _root, _base, _head, include_untracked=False: [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
        ],  # noqa: ARG005
    )

    resolved, notice = module.resolve_command_literal_scope_paths(
        tmp_path,
        explicit_paths=None,
        changed_only=True,
        base=None,
        head=None,
    )

    assert notice is None
    assert resolved == (path.resolve(),)


def test_collect_command_literal_check_result_collects_issues(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'checks'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    sql_path = f'sql{"/"}demo.sql'
    path.write_text(f'SQL_PATH = "{sql_path}"\n', encoding='utf-8')

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.scope_notice is None
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py:1 '
        "contains hard-coded 'sql command path'",
    )


def test_collect_command_literal_check_result_accepts_registered_command_groups(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'justfile'
    path.write_text('mcp:\n    di-effect workspace mcp\n', encoding='utf-8')

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == ()


def test_collect_command_literal_check_result_validates_explicit_command_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'README.md'
    path.write_text(
        '```bash\ndi-effect repo autonomy runtime-manager start\n```\n', encoding='utf-8'
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'README.md:2 contains unregistered di-effect command '
        "'di-effect repo autonomy runtime-manager start'",
    )


def test_collect_command_literal_check_result_validates_env_subcommands(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'README.md'
    path.write_text('```bash\ndi-effect env retired-bootstrap\n```\n', encoding='utf-8')

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        "README.md:2 contains unregistered di-effect command 'di-effect env retired-bootstrap'",
    )


def test_collect_command_literal_check_result_validates_argv_command_literals(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'justfile'
    path.write_text(
        "cmd=['di-effect','repo','autonomy','runtime-manager','start']\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'justfile:1 contains unregistered di-effect command '
        "'di-effect repo autonomy runtime-manager start'",
    )


def test_collect_command_literal_check_result_rejects_hardcoded_command_display_text(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "def main(command_name: str = 'di-effect repo demo') -> int:\n    return 0\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'command display default literal': derive registered "
        'command display text with build_command_plane_tool_text(...) or '
        'COMMAND_PLANE_PUBLIC_ENTRYPOINT',
    )


def test_collect_command_literal_check_result_rejects_retired_command_text_helper(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'from di_effect_tooling.repo.runtime.commands.execution.builders import '
        'build_public_tool_command_text\n',
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'retired command text helper': use command-plane "
        'registry projection build_command_plane_tool_text(...) instead',
    )


def test_collect_command_literal_check_result_rejects_registered_command_text_helper(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "USAGE = build_di_effect_command_text('repo', 'check', 'demo')\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'registered command text helper': use command-plane "
        'registry projection build_command_plane_tool_text(...) for registered '
        'command-plane tools',
    )


def test_collect_command_literal_check_result_rejects_registered_command_argv_helper(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "COMMAND = build_di_effect_command('repo', 'check', 'demo')\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'registered command argv helper': use command-plane "
        'registry projection build_required_command_plane_tool_command(...) for '
        'registered command-plane tools',
    )


def test_collect_command_literal_check_result_rejects_runtime_command_argv_literal(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "command = ['di-effect', 'repo', 'check', 'demo']\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'command argv entrypoint literal': derive registered "
        'runtime argv with command-plane registry builders; keep '
        'build_di_effect_command(...) only for external or bootstrap roots',
    )


def test_collect_command_literal_check_result_rejects_agentic_workflow_without_mcp_profile(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'docs' / 'operations' / 'agentic-workspace.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    command = 'di-effect repo workflow ' + 'agentic'
    path.write_text(
        f'{command} --profile standard --work-provider control_plane\n',
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'docs/operations/agentic-workspace.md:1 contains noncanonical command-plane entrypoint '
        "'agentic workflow profile without MCP profile': declare --mcp-profile and "
        '--work-provider with agentic workflow profiles',
    )


def test_collect_command_literal_check_result_rejects_module_layout_changed_only_cache_drift(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'skills' / 'di-effect-code-change-implementation' / 'SKILL.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    command = 'di-effect repo check layout ' + 'module-layout'
    path.write_text(
        f'{command} --changed-only\n',
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'skills/di-effect-code-change-implementation/SKILL.md:1 contains noncanonical command-plane '
        "entrypoint 'module-layout changed-only without no-cache': use module-layout "
        'changed-only checks with --no-cache to avoid stale layout verdicts',
    )


def test_collect_command_literal_check_result_rejects_bare_tox_command_guidance(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('Run `tox -q` for the matrix.\n', encoding='utf-8')

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'docs/guides/reference/runbook-registry.md:1 contains noncanonical command-plane '
        "entrypoint 'bare tox command entrypoint': use the registered di-effect test "
        'tox-matrix command-plane surface outside the package-owned tox-matrix runtime',
    )


def test_collect_command_literal_check_result_rejects_bare_tox_command_table_cell(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry-justfile-and-ci.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('| RUN-98 | `tox` | Run tox matrix projection |\n', encoding='utf-8')

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'docs/guides/reference/runbook-registry-justfile-and-ci.md:1 contains noncanonical '
        "command-plane entrypoint 'bare tox command entrypoint': use the registered "
        'di-effect test tox-matrix command-plane surface outside the package-owned '
        'tox-matrix runtime',
    )


def test_collect_command_literal_check_result_rejects_command_payload_text_literal(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "payload = {'command': 'di-effect repo check demo'}\n",
        encoding='utf-8',
    )

    result = module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=(path.as_posix(),),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (path.resolve(),)
    assert result.issues == (
        'packages/di-effect-tooling/src/di_effect_tooling/demo.py:1 contains hard-coded '
        "command-plane literal 'command payload text literal': derive machine-readable "
        'command payload text with build_command_plane_tool_text(...) or control-plane '
        'command text helpers',
    )
