"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue as check_residue_boundary
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import capture_lines

# ============================================================================
# Tests
# ============================================================================


def test_main_invokes_cyclopts_entrypoint_with_changed_scope_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(check_residue_boundary, 'run', fake_run)

    exit_code = check_residue_boundary.main(
        ['--full-scope', '--base', 'origin/dev', '--head', 'HEAD', '--exclude-tests']
    )

    assert exit_code == 0
    assert captured
    assert captured[0].changed_only is False
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'
    assert captured[0].include_tests is False


def test_git_diff_output_uses_process_runner_with_working_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []

    def fake_execute_process_command(command: object, **kwargs: object) -> object:
        calls.append((command, kwargs))
        return TestNamespace(returncode=0, stdout='diff payload')

    monkeypatch.setattr(
        check_residue_boundary,
        'execute_process_command',
        fake_execute_process_command,
    )

    output = check_residue_boundary._git_diff_output(  # noqa: SLF001
        root=tmp_path,
        options=('--raw',),
        base=None,
        head=None,
        cached=False,
        pathspecs=('packages/**',),
    )

    assert output == 'diff payload'
    assert calls
    command, kwargs = calls[0]
    assert command == ['git', 'diff', '--raw', '--', 'packages/**']
    assert kwargs == {'cwd': tmp_path, 'check': False, 'capture_output': True}


def test_collect_issues_flags_banned_markers() -> None:
    shim_line = ''.join(
        (
            '"""Compatibility ',
            'shim for ',
            'legacy',
            ' API."""',
        )
    )
    line_map = {
        'packages/example.py': [
            (3, shim_line),
            (10, 'value = 1'),
        ]
    }
    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001
    assert issues == ['packages/example.py:3 contains residue-boundary marker']


def test_collect_issues_flags_root_scripts_tmp_fixture_markers() -> None:
    root_scripts_fixture = 'target = ' + 'tmp_path / ' + repr('scripts') + " / 'demo.py'"
    line_map = {
        'tests/example.py': [
            (7, root_scripts_fixture),
        ]
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == ['tests/example.py:7 contains root-scripts fixture marker']


def test_collect_issues_flags_retired_compat_surfaces() -> None:
    segment = 'com' + 'pat'
    provider_marker = 'compat' + '-provider marker'
    line_map = {
        'packages/example.py': [
            (3, 'module = "di_effect_tooling.repo.' + 'compat"'),
            (4, 'root = ' + "Path('repo') / " + repr(segment)),
            (5, 'path = "repo/' + 'compat/check.py"'),
            (6, 'option = "--' + 'compat-service-user"'),
            (7, 'message = "raw ' + 'compat' + '-provider dependency"'),
        ]
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/example.py:3 contains retired compat module marker',
        'packages/example.py:4 contains split compat path segment marker',
        'packages/example.py:5 contains retired compat path marker',
        'packages/example.py:6 contains compat-cli-option marker',
        f'packages/example.py:7 contains {provider_marker}',
    ]


def test_collect_issues_flags_active_epoch_residue_markers() -> None:
    line_map = {
        'packages/example.py': [
            (3, 'supports ' + 'Python 3.6-3.13'),
            (4, 'requires ' + 'py36+-safe executor offload'),
            (5, 'adapter = "' + 'pydantic v1' + '"'),
        ]
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/example.py:3 contains retired Python 3.6 support marker',
        'packages/example.py:4 contains retired py36 support marker',
        'packages/example.py:5 contains retired Pydantic 1 support marker',
    ]


def test_collect_issues_flags_ci_pydantic_epoch_residue() -> None:
    line_map = {
        '.config/ci/README.md': [
            (12, 'Additional jobs validate ' + 'pydantic v1 vs v2' + ' behavior.'),
        ]
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        '.config/ci/README.md:12 contains retired Pydantic 1 support marker',
    ]


def test_collect_issues_flags_active_typing_backport_guidance() -> None:
    line_map = {
        'docs/adr/templates/adr-template.md': [
            (
                144,
                'Prefer stdlib typing surfaces; use `typing_extensions` only when admitted.',
            ),
        ],
        'packages/di-effect-tooling/src/example.py': [
            (18, "_RETIRED_TYPING_BACKPORT_MODULE = 'typing_extensions'"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'docs/adr/templates/adr-template.md:144 contains retired typing backport guidance marker',
    ]


def test_collect_issues_flags_active_typing_backport_executable_lane() -> None:
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (22, "defaults.required_typing_backport_dependency = 'typing-extensions'"),
        ],
        'tests/unit/example_test.py': [
            (8, "assert not hasattr(defaults, 'required_typing_backport_dependency')"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:22 contains retired typing backport executable lane marker',
    ]


def test_collect_issues_flags_active_control_plane_session_aliases() -> None:
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (31, 'def describe_shared_checkout_session_conflict(root):'),
            (
                32,
                '    """Return a writer conflict for compatibility with older session-guard callers."""',
            ),
        ],
        'tests/unit/example_test.py': [
            (9, "assert not hasattr(module, 'describe_shared_checkout_session_conflict')"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:31 contains retired control-plane session alias marker',
        'packages/di-effect-tooling/src/example.py:32 contains retired control-plane session alias marker',
    ]


def test_collect_issues_flags_active_tml_config_extension_aliases() -> None:
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (41, "extra_loaders = {'.tml': load_toml_mapping}"),
        ],
        'tests/unit/example_test.py': [
            (11, "assert '.tml' not in supported_extensions"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:41 contains retired config extension alias marker',
    ]


def test_collect_issues_flags_active_json_config_section_compatibility() -> None:
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (51, "help='Config section or JSON key path.'"),
            (
                52,
                "help='Config section path (TOML tables; JSON key path only for compatibility).'",
            ),
        ],
        'tests/unit/example_test.py': [
            (12, "assert 'JSON key path' not in help_text"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:51 contains retired JSON config section marker',
        'packages/di-effect-tooling/src/example.py:52 contains retired JSON config section marker',
    ]


def test_collect_issues_flags_active_bootstrap_config_noop_markers() -> None:
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (
                61,
                ''.join(
                    (
                        "help='Compatibility no-",
                        'op retained for stable invocation ',
                        "surfaces.'",
                    )
                ),
            ),
        ],
        'tests/unit/example_test.py': [
            (14, "assert '--config' not in help_text"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:61 contains retired bootstrap config no-op marker',
    ]


def test_collect_issues_flags_active_mcp_auth_token_fallback_markers() -> None:
    flag = '--use-' + 'mcp-auth-token-fallback'
    no_flag = '--no-' + 'mcp-auth-token-fallback'
    field = 'use_' + 'mcp_auth_token_fallback'
    helper = 'WORK_TRACKING_' + 'MCP_FALLBACK_OPTION_HELP'
    used_field = 'used_' + 'mcp_auth_token_fallback'
    token_metadata = 'token_' + 'fallback_applied'
    url_metadata = 'url_' + 'fallback_applied'
    metadata_helper = '_fallback_' + 'metadata'
    policy_constant = ''.join(
        ('POLICY_WORK_TRACKING_', 'MASTER_SWITCH_', 'USE_', 'MCP_', 'AUTH_', 'FALLBACK_ENV')
    )
    policy_env = ''.join(
        ('DI_EFFECT_POLICY_WORK_TRACKING_', 'MASTER_SWITCH_', 'USE_', 'MCP_', 'AUTH_', 'FALLBACK')
    )
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (71, f'option = "{flag}/{no_flag}"'),
            (72, f'{field} = True'),
            (73, f'help = {helper}'),
            (74, f'{policy_constant} = "{policy_env}"'),
            (75, f'{used_field} = False'),
            (76, f'"{token_metadata}": False'),
            (77, f'"{url_metadata}": False'),
            (78, f'def {metadata_helper}(): ...'),
        ],
        'tests/unit/example_test.py': [
            (16, 'assert "mcp-auth-token-fallback" not in help_text'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:71 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:72 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:73 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:74 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:75 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:76 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:77 contains retired MCP auth-token fallback marker',
        'packages/di-effect-tooling/src/example.py:78 contains retired MCP auth-token fallback marker',
    ]


def test_collect_issues_flags_active_ci_gitlab_skip_alias_markers() -> None:
    flag = '--skip-' + 'gitlab-ci-lint'
    field = 'skip_' + 'gitlab_ci_lint'
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (81, f'option = "{flag}"'),
            (82, f'{field} = True'),
        ],
        'tests/unit/example_test.py': [
            (18, 'assert "--skip-" + "gitlab-ci-lint" not in help_text'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:81 contains retired CI GitLab skip alias marker',
        'packages/di-effect-tooling/src/example.py:82 contains retired CI GitLab skip alias marker',
    ]


def test_collect_issues_flags_active_section_governance_check_noop_markers() -> None:
    sections_command = 'repo check governance sections --' + 'check'
    root_sections_command = 'repo check governance root-sections --' + 'check'
    help_text = 'Retained for CLI ' + 'compatibility; check-only is the default behavior'
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (91, f'command = "{sections_command}"'),
            (92, f'command = "{root_sections_command}"'),
            (93, f'help_text = "{help_text}"'),
        ],
        'tests/unit/example_test.py': [
            (20, 'assert "sections --" + "check" not in command'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:91 contains retired section-governance check no-op marker',
        'packages/di-effect-tooling/src/example.py:92 contains retired section-governance check no-op marker',
        'packages/di-effect-tooling/src/example.py:93 contains retired section-governance check no-op marker',
    ]


def test_collect_issues_flags_active_workflow_runtime_noop_provider_markers() -> None:
    provider = 'no' + 'op'
    fallback = provider + '-fallback'
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (101, f'strategy = "{fallback}"'),
            (102, f'label = "Runtime health check ({provider})"'),
            (103, f'runtime_provider="{provider}"'),
            (104, f'"runtime_provider": "{provider}"'),
            (105, f'"{provider}": {{}}'),
        ],
        'tests/unit/example_test.py': [
            (22, 'assert "no" + "op" not in provider'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:101 contains retired workflow runtime noop provider marker',
        'packages/di-effect-tooling/src/example.py:102 contains retired workflow runtime noop provider marker',
        'packages/di-effect-tooling/src/example.py:103 contains retired workflow runtime noop provider marker',
        'packages/di-effect-tooling/src/example.py:104 contains retired workflow runtime noop provider marker',
        'packages/di-effect-tooling/src/example.py:105 contains retired workflow runtime noop provider marker',
    ]


def test_collect_issues_flags_active_githook_env_fallback_markers() -> None:
    hook_env_path = '.githooks/_hook/repo/' + 'env.py'
    hook_env_import = '_hook.repo.' + 'env'
    fallback_names = [
        '_fallback_' + 'read_hook_text_lines',
        '_fallback_' + 'merge_process_env',
        '_fallback_' + 'load_env_file',
        '_fallback_' + 'resolve_tools_env_file',
        '_' + 'FALLBACKS',
    ]
    line_map = {
        'packages/di-effect-tooling/src/example.py': [
            (111, f'path = "{hook_env_path}"'),
            (112, f'from {hook_env_import} import read_lines'),
            (113, f'def {fallback_names[0]}(): ...'),
            (114, f'def {fallback_names[1]}(): ...'),
            (115, f'def {fallback_names[2]}(): ...'),
            (116, f'def {fallback_names[3]}(): ...'),
            (117, f'{fallback_names[4]} = object()'),
        ],
        'tests/unit/example_test.py': [
            (24, 'assert "_hook.repo." + "env" not in import_text'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/example.py:111 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:112 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:113 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:114 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:115 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:116 contains retired githook env fallback marker',
        'packages/di-effect-tooling/src/example.py:117 contains retired githook env fallback marker',
    ]


def test_collect_issues_flags_retired_control_plane_project_markers() -> None:
    authority_module = 'di_effect_cli.control_plane.commands.operations.' + 'authority_sync'
    reason = 'legacy_work_tracking_sync_' + 'removed'
    surface = 'control-plane.' + 'project'
    retired_message = '_RETIRED_' + 'PROJECTION_MESSAGE'
    unavailable_message = 'External authority projection is not ' + 'available'
    line_map = {
        'packages/di-effect-cli/src/example.py': [
            (121, f'from {authority_module} import run_project'),
            (122, f'reason = "{reason}"'),
            (123, f'surface = "{surface}"'),
            (124, f'{retired_message} = "removed"'),
            (125, f'message = "{unavailable_message}"'),
        ],
        'tests/unit/example_test.py': [
            (24, 'assert "control-plane." + "project" not in help_text'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-cli/src/example.py:121 contains retired control-plane project marker',
        'packages/di-effect-cli/src/example.py:122 contains retired control-plane project marker',
        'packages/di-effect-cli/src/example.py:123 contains retired control-plane project marker',
        'packages/di-effect-cli/src/example.py:124 contains retired control-plane project marker',
        'packages/di-effect-cli/src/example.py:125 contains retired control-plane project marker',
    ]


def test_collect_issues_flags_retired_global_registry_failure_shell_markers() -> None:
    names = [
        'set_map_backend_' + 'mode',
        'reset_map_backend_' + 'selection',
        'register_config_' + 'loader',
        'list_config_' + 'loaders',
        'reset_config_' + 'loaders',
        'register_config_' + 'source',
        'list_config_' + 'sources',
        'reset_config_' + 'sources',
    ]
    messages = [
        'Global map backend selection was ' + 'removed',
        'Global config loader registry was ' + 'removed',
        'Global config source registry was ' + 'removed',
    ]
    line_map = {
        'packages/di-effect-core/src/example.py': [
            (131, f'def {names[0]}(): ...'),
            (132, f'def {names[1]}(): ...'),
            (133, f'message = "{messages[0]}"'),
        ],
        'packages/di-effect-stdlib/src/example.py': [
            (141, f'def {names[2]}(): ...'),
            (142, f'def {names[3]}(): ...'),
            (143, f'def {names[4]}(): ...'),
            (144, f'def {names[5]}(): ...'),
            (145, f'def {names[6]}(): ...'),
            (146, f'def {names[7]}(): ...'),
            (147, f'message = "{messages[1]}"'),
            (148, f'message = "{messages[2]}"'),
        ],
        'tests/unit/example_test.py': [
            (24, 'assert not hasattr(module, "set_map_backend_" + "mode")'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-core/src/example.py:131 contains retired global registry failure shell marker',
        'packages/di-effect-core/src/example.py:132 contains retired global registry failure shell marker',
        'packages/di-effect-core/src/example.py:133 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:141 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:142 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:143 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:144 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:145 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:146 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:147 contains retired global registry failure shell marker',
        'packages/di-effect-stdlib/src/example.py:148 contains retired global registry failure shell marker',
    ]


def test_filter_scan_paths_includes_ci_and_adr_template_guidance() -> None:
    paths = check_residue_boundary._filter_scan_paths(  # noqa: SLF001
        [
            '.config/ci/README.md',
            '.config/ci/templates/hosted/gitlab-ci.yml',
            '.config/tooling/repo/optional_dependencies.toml',
            'docs/adr/templates/adr-template.md',
        ],
        include_tests=True,
    )

    assert paths == [
        '.config/ci/README.md',
        '.config/ci/templates/hosted/gitlab-ci.yml',
        'docs/adr/templates/adr-template.md',
    ]


def test_collect_issues_checks_active_docs_for_epoch_residue_without_generic_noise() -> None:
    line_map = {
        'docs/adr/accepted/adr-example.md': [
            (7, 'The rejected option kept a ' + 'deprecated ' + 'alias.'),
            (8, 'The live compatibility row still says ' + 'Python 3.6+'),
        ]
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'docs/adr/accepted/adr-example.md:8 contains retired Python 3.6 support marker'
    ]


def test_collect_issues_flags_retired_compat_paths() -> None:
    bad_path = 'packages/di-effect-tooling/src/di_effect_tooling/repo/' + 'compat' + '/runtime.py'
    line_map = {
        bad_path: [
            (1, 'VALUE = 1'),
        ],
        'packages/di-effect-tooling/src/di_effect_tooling/repo/portability/python312/test_readiness.py': [
            (1, 'VALUE = 2'),
        ],
        'packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py': [
            (1, 'VALUE = 3'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [f'{bad_path}:1 contains retired compat path marker']


def test_collect_issues_flags_retired_python_ast_literal_fallbacks() -> None:
    line_map = {
        'packages/demo.py': [
            (4, "value = getattr(node, 's', None)"),
            (5, 'isinstance(node, ast.Str)'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:4 contains retired Python AST literal fallback marker',
        'packages/demo.py:5 contains retired Python AST literal fallback marker',
    ]


def test_collect_issues_flags_retired_docos_registry_legacy_keys() -> None:
    line_map = {
        'packages/demo.py': [
            (4, '"""Return registry document rows from current or legacy payload keys."""'),
            (5, "for legacy_key in ('docs', 'entries'):"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:4 contains retired DocOS registry legacy key marker',
        'packages/demo.py:5 contains retired DocOS registry legacy key marker',
    ]


def test_collect_issues_flags_retired_decision_ledger_legacy_impact_migration() -> None:
    legacy_cells = 'LEGACY_' + 'LEDGER_CELLS'
    migration_helper = 'impact_added_without_' + 'core_change'
    migration_text = 'schema-only migration that adds missing ledger ' + 'Impact cells'
    line_map = {
        'packages/demo.py': [
            (4, f'{legacy_cells} = 5'),
            (5, f'def {migration_helper}(): ...'),
            (6, migration_text),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:4 contains retired decision-ledger legacy impact migration marker',
        'packages/demo.py:5 contains retired decision-ledger legacy impact migration marker',
        'packages/demo.py:6 contains retired decision-ledger legacy impact migration marker',
    ]


def test_collect_issues_flags_retired_active_doc_links_spec_key() -> None:
    line_map = {
        'docs/guides/demo.md': [
            (8, '  spec: openspec/specs/change-lifecycle/spec.md'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'docs/guides/demo.md:8 contains retired active-doc links.spec marker',
    ]


def test_collect_issues_flags_retired_doc_redirect_mapping_source_aliases() -> None:
    alias_name = 'Compatibility' + 'MappingSource'
    line_map = {
        'packages/demo.py': [
            (4, f'{alias_name} = DocRedirectMappingSource'),
            (5, f'mapping_source = module.{alias_name}(label="demo")'),
        ],
        'tests/unit/example_test.py': [
            (7, f'assert not hasattr(module, "{alias_name}")'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:4 contains retired doc redirect mapping source alias marker',
        'packages/demo.py:5 contains retired doc redirect mapping source alias marker',
    ]


def test_collect_issues_flags_retired_module_layout_proof_section_headers() -> None:
    compatibility_header = '# Compatibility ' + 'Surface'
    delegation_header = '# Direct ' + 'Delegations'
    line_map = {
        'packages/demo.py': [
            (8, compatibility_header),
        ],
        'tests/unit/test_demo.py': [
            (12, delegation_header),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:8 contains retired module-layout proof section marker',
        'tests/unit/test_demo.py:12 contains retired module-layout proof section marker',
    ]


def test_collect_issues_flags_retired_optional_pydantic_compat_import_aliases() -> None:
    import_target = 'di_effect_core.optional.frameworks.' + 'pydantic'
    alias_name = 'com' + 'pat'
    line_map = {
        'tests/unit/di_effect_core/test_optional_pydantic.py': [
            (11, f'import {import_target} as {alias_name}'),
        ],
        'packages/demo.py': [
            (12, f'from {import_target} import resolve_model_validator'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        (
            'tests/unit/di_effect_core/test_optional_pydantic.py:11 contains retired optional '
            'pydantic compat import alias marker'
        ),
    ]


def test_collect_issues_flags_responsible_agent_aliases_in_sync_domains() -> None:
    alias_flag = '--' + 'owner'
    alias_key = ''.join(('ow', 'ner'))
    line_map = {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py': [
            (8, f'flag = "{alias_flag}"'),
        ],
        'tests/unit/di_effect_tooling/repo/skill_discovery/sync/test_control.py': [
            (9, f'payload = {{{alias_key!r}: "bot"}}'),
        ],
        '.config/tooling/repo/example.toml': [
            (1, 'owner = "architecture-committee"'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py:8 contains retired responsible-agent alias marker',
        'tests/unit/di_effect_tooling/repo/skill_discovery/sync/test_control.py:9 contains retired responsible-agent alias marker',
    ]


def test_run_changed_only_fails_on_detected_markers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    title = check_residue_boundary.CHECK_TITLE
    hint = check_residue_boundary.CHECK_HINT
    monkeypatch.setattr(check_residue_boundary, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_residue_boundary,
        '_collect_changed_only_lines',
        lambda **_kwargs: {
            'packages/example.py': [
                (
                    8,
                    ''.join(
                        (
                            'deprecated ',
                            'alias retained',
                        )
                    ),
                )
            ]
        },
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    issue_message = ''.join(
        (
            'packages/example.py:8 contains obsolete-',
            'alias marker',
        )
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=[issue_message],
        hint=hint,
    )
    args = TestNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)
    assert check_residue_boundary._run_residue_boundary_check(args) == 1  # noqa: SLF001
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                title,
                issues=[issue_message],
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': title,
                'report_sections': report_sections,
            },
        )
    ]


def test_run_changed_only_passes_when_no_markers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    success_message = f'{check_residue_boundary.CHECK_TITLE} passed.'
    monkeypatch.setattr(check_residue_boundary, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_residue_boundary,
        '_collect_changed_only_lines',
        lambda **_kwargs: {'packages/example.py': [(2, 'value = compute()')]},
    )
    args = TestNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)
    assert check_residue_boundary._run_residue_boundary_check(args) == 0  # noqa: SLF001
    assert messages == [success_message]


def test_run_changed_only_skips_when_changed_files_cannot_be_resolved(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.setattr(check_residue_boundary, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_residue_boundary,
        '_collect_changed_only_lines',
        lambda **_kwargs: None,
    )

    args = TestNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)

    assert check_residue_boundary._run_residue_boundary_check(args) == 0  # noqa: SLF001
    expected = f'{check_residue_boundary.CHECK_TITLE} skipped: unable to resolve changed files.'
    assert messages == [expected]


def test_allowlist_tracks_policy_self_surface_only() -> None:
    assert (  # noqa: SLF001
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/boundaries/residue.py'
        in check_residue_boundary._ALLOWLISTED_PATHS
    )
    assert (  # noqa: SLF001
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor_scan.py'
        not in check_residue_boundary._ALLOWLISTED_PATHS
    )
    assert (  # noqa: SLF001
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor_recommendations.py'
        not in check_residue_boundary._ALLOWLISTED_PATHS
    )


def test_resolve_worktree_line_rows_prefers_current_file_content(tmp_path: Path) -> None:
    path = tmp_path / 'packages' / 'example.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('line 1\ncurrent safe content\nline 3\n', encoding='utf-8')

    rows = check_residue_boundary._resolve_worktree_line_rows(  # noqa: SLF001
        path,
        [
            (2, ''.join(('compatibility ', 'shim'))),
            (2, ''.join(('re-', 'export-only shell'))),
            (4, 'out of range fallback'),
        ],
    )

    assert rows == [
        (2, 'current safe content'),
        (4, 'out of range fallback'),
    ]


def test_collect_changed_only_lines_uses_worktree_content_over_stale_cached_patch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages' / 'example.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('line 1\nsafe current content\n', encoding='utf-8')

    monkeypatch.setattr(check_residue_boundary, 'resolve_diff_base', lambda _root, _base: None)
    monkeypatch.setattr(
        check_residue_boundary,
        'git_changed_files',
        lambda _root, _base, _head: ['packages/example.py'],
    )
    monkeypatch.setattr(
        check_residue_boundary,
        '_git_diff_patch',
        lambda **kwargs: (
            '+++ b/packages/example.py\n@@ -2 +2 @@\n+' + ''.join(('compatibility ', 'shim')) + '\n'
            if kwargs['cached']
            else '+++ b/packages/example.py\n@@ -2 +2 @@\n+safe current content\n'
        ),
    )

    rows = check_residue_boundary._collect_changed_only_lines(  # noqa: SLF001
        root=tmp_path,
        base=None,
        head=None,
        include_tests=False,
    )

    assert rows == {
        'packages/example.py': [
            (2, 'safe current content'),
        ]
    }


def test_filter_scan_paths_includes_githooks_python_and_extensionless_surfaces() -> None:
    paths = check_residue_boundary._filter_scan_paths(  # noqa: SLF001
        [
            '.githooks/pre-commit',
            '.githooks/README.md',
            '.githooks/_hook/repo/loading.py',
            '.githooks/local.sh',
            'var/cache/generated.py',
        ],
        include_tests=False,
    )

    assert paths == [
        '.githooks/pre-commit',
        '.githooks/README.md',
        '.githooks/_hook/repo/loading.py',
    ]


def test_collect_full_scope_lines_includes_githook_extensionless_entrypoints(
    tmp_path: Path,
) -> None:
    readme = tmp_path / '.githooks' / 'README.md'
    entrypoint = tmp_path / '.githooks' / 'pre-commit'
    helper = tmp_path / '.githooks' / '_hook' / 'repo' / 'loading.py'
    helper.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text('tracked docs\n', encoding='utf-8')
    entrypoint.write_text(
        'from _pre_commit.entrypoint import run_pre_commit_hook\nrun_pre_commit_hook()\n',
        encoding='utf-8',
    )
    helper.write_text('VALUE = 1\n', encoding='utf-8')

    line_map = check_residue_boundary._collect_full_scope_lines(  # noqa: SLF001
        root=tmp_path,
        include_tests=False,
    )

    assert line_map['.githooks/README.md'] == [(1, 'tracked docs')]
    assert line_map['.githooks/pre-commit'] == [
        (1, 'from _pre_commit.entrypoint import run_pre_commit_hook'),
        (2, 'run_pre_commit_hook()'),
    ]
    assert line_map['.githooks/_hook/repo/loading.py'] == [(1, 'VALUE = 1')]
