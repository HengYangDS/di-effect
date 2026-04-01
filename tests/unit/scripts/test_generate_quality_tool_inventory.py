"""Tests for scripts.generate.generate_quality_tool_inventory."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.generate import generate_quality_tool_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_parse_justfile_recipes_extracts_recipe_commands():
    recipes = module._parse_justfile_recipes(  # noqa: SLF001
        '\n'.join(
            [
                'check: lint test',
                '    just policy',
                'lint:',
                '    @python -m scripts.checks.check_ini_syntax',
                'name := "value"',
                'docs:',
                '    python -m scripts.run.run_doc_checks_fast',
            ]
        )
    )
    assert recipes['check'] == ['just policy']
    assert recipes['lint'] == ['python -m scripts.checks.check_ini_syntax']
    assert recipes['docs'] == ['python -m scripts.run.run_doc_checks_fast']


def test_is_quality_recipe_matches_name_and_command():
    assert module._is_quality_recipe('lint', ['echo hello']) is True  # noqa: SLF001
    assert (
        module._is_quality_recipe('build', ['python -m scripts.checks.check_ini_syntax'])  # noqa: SLF001
        is True
    )
    assert module._is_quality_recipe('build', ['glab ci lint .gitlab-ci.yml']) is True  # noqa: SLF001
    assert module._is_quality_recipe('deploy', ['python -m scripts.ops.airflow_ops']) is False  # noqa: SLF001


def test_normalize_script_token_handles_module_and_path():
    assert module._normalize_script_token('scripts.checks.check_doc_anchors') == (  # noqa: SLF001
        'scripts/checks/check_doc_anchors.py'
    )
    assert module._normalize_script_token('scripts/checks/check_doc_anchors.py') == (  # noqa: SLF001
        'scripts/checks/check_doc_anchors.py'
    )


def test_normalize_command_tokens_collapses_python_executable():
    command = module._normalize_command_tokens(  # noqa: SLF001
        [
            r'C:\Python312\python.exe',
            '-m',
            'scripts.run.run_policy',
            '--mode',
            'full',
        ]
    )
    assert command[0] == 'python'
    assert command[1:] == ['-m', 'scripts.run.run_policy', '--mode', 'full']


def test_normalize_command_tokens_relativizes_repo_absolute_paths(tmp_path: Path):
    absolute_repo_path = (
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    ).as_posix()
    command = module._normalize_command_tokens(  # noqa: SLF001
        [
            '/usr/local/bin/python',
            'scripts/checks/check_typevar_imports.py',
            absolute_repo_path,
        ],
        root=tmp_path,
    )
    assert command == [
        'python',
        'scripts/checks/check_typevar_imports.py',
        'packages/di-effect-core/src/di_effect_core',
    ]


def test_render_markdown_contains_key_sections():
    markdown = module._render_markdown(  # noqa: SLF001
        {
            'generated_at_utc': '2026-03-05T00:00:00+00:00',
            'summary': {
                'policy_step_count': 1,
                'policy_tool_count': 1,
                'pre_commit_hook_count': 1,
                'pre_commit_tool_count': 1,
                'just_recipe_count': 1,
                'just_command_count': 1,
                'lint_config_file_count': 1,
                'external_quality_tool_count': 1,
                'targeted_external_quality_tool_count': 1,
                'external_quality_tool_target_count': 2,
                'runtime_probe_external_quality_tool_count': 1,
                'tool_stack_count': 2,
                'primary_tool_stack_count': 1,
                'exploratory_tool_stack_count': 1,
                'default_enabled_tool_stack_count': 1,
                'launchable_tool_stack_count': 2,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 2,
                'delegated_launcher_tool_stack_count': 0,
                'multi_variant_tool_stack_count': 0,
                'readme_only_tool_stack_count': 0,
                'default_proof_tool_stack_count': 1,
                'uncovered_check_script_count': 1,
                'uncovered_run_script_count': 1,
            },
            'policy': {
                'mode_summaries': [{'mode': 'full', 'step_count': 1, 'will_run_count': 1}],
                'steps': [
                    {
                        'label': 'Check markdown lint',
                        'tool': 'scripts.checks.check_markdown_lint',
                        'modes_will_run': ['full'],
                        'requires': ['markdown'],
                        'command': ['python', 'scripts/checks/check_markdown_lint.py'],
                    }
                ],
            },
            'pre_commit': {
                'hooks': [
                    {
                        'repo': 'local',
                        'id': 'check-markdown-lint',
                        'tool': 'scripts/checks/check_markdown_lint.py',
                        'stages': ['manual'],
                        'entry': 'python -m scripts.checks.check_markdown_lint',
                    }
                ]
            },
            'justfile': {
                'recipes': [
                    {
                        'name': 'lint',
                        'commands': [
                            {
                                'command': 'python -m scripts.checks.check_markdown_lint',
                                'tool': 'scripts.checks.check_markdown_lint',
                            }
                        ],
                    }
                ]
            },
            'lint_configs': {'files': ['.config/lint/markdown/.markdownlint-cli2.yaml']},
            'external_quality_tools': {
                'tools': [
                    {
                        'name': 'glab',
                        'category': 'validator',
                        'target_kind': 'gitlab-pipelines',
                        'target_selector': 'gitlab-ci',
                        'target_count': 2,
                        'runtime_probe': True,
                        'auto_fix': False,
                        'entrypoints': [
                            'scripts.maintenance.gitlab_ci_validation',
                            'scripts.maintenance.hosted_ci_validation',
                        ],
                        'sample_targets': [
                            '.gitlab-ci.yml',
                            '.config/ci/gitlab-ci.local.yml',
                        ],
                    }
                ]
            },
            'tool_stacks': {
                'launcher_counts': {
                    'compose': 2,
                    'runtime-manager': 0,
                    'module': 0,
                    'script': 0,
                    'readme-only': 0,
                },
                'launchable_count': 2,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_count': 2,
                'delegated_launcher_count': 0,
                'multi_variant_count': 0,
                'tier_counts': {'primary': 1, 'extended': 0, 'exploratory': 1},
                'proof_lane_counts': {'default': 1, 'scheduled': 0, 'manual': 1},
                'stacks': [
                    {
                        'name': 'agentic',
                        'tier': 'primary',
                        'proof_lane': 'default',
                        'default_enabled': True,
                        'area': 'runtime_foundations',
                        'launcher': 'compose',
                        'launcher_targets': ['docker compose'],
                        'unified_launcher': True,
                        'variant_names': ['agentic-tools'],
                        'compose': ['tools/agentic/docker-compose.agentic-tools.yml'],
                        'readme': 'tools/agentic/README.md',
                    },
                    {
                        'name': 'bi',
                        'tier': 'exploratory',
                        'proof_lane': 'manual',
                        'default_enabled': False,
                        'area': 'analytics_and_observability',
                        'launcher': 'compose',
                        'launcher_targets': ['docker compose'],
                        'unified_launcher': True,
                        'variant_names': ['superset'],
                        'compose': ['tools/bi/docker-compose.superset.yml'],
                        'readme': '',
                    },
                ],
            },
            'script_coverage': {
                'uncovered_check_scripts': ['scripts/checks/check_doc_size.py'],
                'uncovered_run_scripts': ['scripts/run/run_docs.py'],
            },
        }
    )
    assert '## Policy Steps' in markdown
    assert '## External Quality Tools' in markdown
    assert '## Tool Stack Posture' in markdown
    assert '## Pre-commit Hooks' in markdown
    assert '## just Quality Recipes' in markdown
    assert '| `glab` | `validator` | `gitlab-pipelines` | `gitlab-ci` | 2 | yes | no |' in markdown
    assert '| `agentic` | `primary` | `default` | yes |' in markdown
    assert '`scripts/checks/check_doc_size.py`' in markdown


def test_render_markdown_includes_delegated_launcher_profiles():
    markdown = module._render_markdown(  # noqa: SLF001
        {
            'generated_at_utc': '2026-03-05T00:00:00+00:00',
            'summary': {
                'tool_stack_count': 1,
                'launchable_tool_stack_count': 1,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 0,
                'delegated_launcher_tool_stack_count': 1,
                'multi_variant_tool_stack_count': 0,
                'profiled_launcher_tool_stack_count': 1,
                'curated_action_tool_stack_count': 0,
                'readme_only_tool_stack_count': 0,
            },
            'policy': {'mode_summaries': [], 'steps': []},
            'pre_commit': {'hooks': []},
            'justfile': {'recipes': []},
            'lint_configs': {'files': []},
            'tool_stacks': {
                'tier_counts': {'primary': 1, 'extended': 0, 'exploratory': 0},
                'proof_lane_counts': {'default': 1, 'scheduled': 0, 'manual': 0},
                'launcher_counts': {
                    'compose': 0,
                    'runtime-manager': 0,
                    'module': 1,
                    'script': 0,
                    'readme-only': 0,
                },
                'stacks': [
                    {
                        'name': 'mcp',
                        'tier': 'primary',
                        'proof_lane': 'default',
                        'default_enabled': True,
                        'area': 'runtime_foundations',
                        'launcher': 'module',
                        'variant_names': [],
                        'launcher_profile_count': 1,
                        'launcher_profiles': [
                            {
                                'variant': '',
                                'target': 'di_effect_tooling.mcp',
                                'actions': [],
                                'action_aliases': [],
                                'default_args': [],
                                'example_actions': ['doctor', 'smoke'],
                                'passthrough_actions': True,
                                'forward_action': True,
                            }
                        ],
                        'compose': [],
                        'readme': 'tools/mcp/README.md',
                    }
                ],
            },
            'script_coverage': {
                'uncovered_check_scripts': [],
                'uncovered_run_scripts': [],
            },
        }
    )

    assert '### Delegated Launcher Profiles' in markdown
    assert '`di_effect_tooling.mcp`' in markdown
    assert '`passthrough`' in markdown


def test_collect_tool_stack_inventory_summarizes_registry(monkeypatch):
    monkeypatch.setattr(
        module,
        'TOOL_STACK_REGISTRY',
        (
            SimpleNamespace(
                name='agentic',
                area='runtime_foundations',
                tier='primary',
                proof_lane='default',
                default_enabled=True,
                readme='tools/agentic/README.md',
                compose=('tools/agentic/docker-compose.agentic-tools.yml',),
                launcher='compose',
                launcher_profiles=(),
            ),
            SimpleNamespace(
                name='bi',
                area='analytics_and_observability',
                tier='exploratory',
                proof_lane='manual',
                default_enabled=False,
                readme='tools/bi/README.md',
                compose=('tools/bi/docker-compose.superset.yml',),
                launcher='compose',
                launcher_profiles=(),
            ),
        ),
    )

    payload = module._collect_tool_stack_inventory(  # noqa: SLF001
        tool_stack_registry=module.TOOL_STACK_REGISTRY,
        launcher_kinds=module.TOOL_STACK_LAUNCHER_KINDS,
        runtime_surface_fn=module.tool_stack_runtime_surface,
    )

    assert payload['stack_count'] == 2
    assert payload['default_enabled_count'] == 1
    assert payload['launchable_count'] == 2
    assert payload['launcher_coverage_pct'] == 100.0
    assert payload['compose_launcher_count'] == 2
    assert payload['delegated_launcher_count'] == 0
    assert payload['multi_variant_count'] == 0
    assert payload['profiled_launcher_count'] == 0
    assert payload['curated_action_count'] == 0
    assert payload['launcher_counts']['readme-only'] == 0
    assert payload['tier_counts'] == {
        'primary': 1,
        'extended': 0,
        'exploratory': 1,
    }
    assert payload['proof_lane_counts'] == {
        'default': 1,
        'scheduled': 0,
        'manual': 1,
    }
    assert payload['default_enabled_stacks'] == ['agentic']
    assert payload['stacks'][0]['launcher'] == 'compose'
    assert payload['stacks'][0]['variant_names'] == ['superset']
    assert payload['stacks'][0]['name'] == 'bi'
    assert payload['stacks'][1]['name'] == 'agentic'


def test_build_payload_includes_external_quality_tool_inventory(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module, '_collect_policy_inventory', lambda _root: {'step_count': 1, 'tool_count': 1}
    )
    monkeypatch.setattr(
        module,
        '_collect_pre_commit_inventory',
        lambda _root: {'hook_count': 2, 'tool_count': 2},
    )
    monkeypatch.setattr(
        module,
        '_collect_justfile_inventory',
        lambda _root: {'recipe_count': 3, 'command_count': 5},
    )
    monkeypatch.setattr(module, '_collect_lint_config_inventory', lambda _root: {'file_count': 4})
    monkeypatch.setattr(
        module,
        '_collect_external_quality_tool_inventory',
        lambda _root: {
            'tool_count': 4,
            'targeted_tool_count': 4,
            'target_count': 7,
            'runtime_probe_count': 4,
            'auto_fix_count': 1,
            'tools': [{'name': 'actionlint'}],
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_tool_stack_inventory',
        lambda **_kwargs: {
            'stack_count': 6,
            'tier_counts': {'primary': 2, 'exploratory': 1},
            'default_enabled_count': 2,
            'launchable_count': 6,
            'launcher_coverage_pct': 100.0,
            'compose_launcher_count': 4,
            'delegated_launcher_count': 2,
            'multi_variant_count': 1,
            'profiled_launcher_count': 2,
            'curated_action_count': 1,
            'launcher_counts': {'readme-only': 0},
            'proof_lane_counts': {'default': 2},
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_script_inventory',
        lambda *_args, **_kwargs: {
            'check_script_count': 8,
            'run_script_count': 9,
            'direct_referenced_script_count': 10,
            'covered_script_count': 11,
            'uncovered_check_scripts': ['scripts/checks/check_lonely.py'],
            'uncovered_run_scripts': ['scripts/run/run_lonely.py'],
        },
    )
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-03-29T00:00:00Z')

    payload = module._build_payload(tmp_path)  # noqa: SLF001

    assert payload['generated_at_utc'] == '2026-03-29T00:00:00Z'
    assert payload['external_quality_tools']['tool_count'] == 4
    assert payload['external_quality_tools']['tools'] == [{'name': 'actionlint'}]
    assert payload['summary']['external_quality_tool_count'] == 4
    assert payload['summary']['targeted_external_quality_tool_count'] == 4
    assert payload['summary']['external_quality_tool_target_count'] == 7
    assert payload['summary']['runtime_probe_external_quality_tool_count'] == 4


def test_collect_script_inventory_expands_transitive_script_references(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'checks').mkdir(parents=True, exist_ok=True)
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'checks' / 'check_leaf.py').write_text(
        '"""leaf"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'checks' / 'helper_module.py').write_text(
        '"""helper"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'checks' / 'check_lonely.py').write_text(
        '"""lonely"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_parent.py').write_text(
        '\n'.join(
            [
                'from scripts.run.helper_plan import build_plan',
                '',
                'def main() -> int:',
                '    return 0',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'helper_plan.py').write_text(
        '\n'.join(
            [
                'from scripts.checks import check_leaf',
                '',
                'LEAF = "scripts.checks.check_leaf"',
                '',
                'def build_plan():',
                '    return [check_leaf, LEAF]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={
            'steps': [
                {
                    'script_paths': ['scripts/run/run_parent.py'],
                }
            ]
        },
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
        load_governance_kernel_profile_fn=module.load_governance_kernel_profile,
    )

    assert inventory['check_script_count'] == 2
    assert inventory['run_script_count'] == 1
    assert inventory['direct_referenced_script_count'] == 1
    assert inventory['covered_script_count'] >= 3
    assert inventory['uncovered_check_scripts'] == ['scripts/checks/check_lonely.py']
    assert inventory['uncovered_run_scripts'] == []


def test_collect_script_inventory_marks_justfile_script_tools_as_covered(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'checks').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'checks' / 'check_section_headers.py').write_text(
        '"""root-critical wrapper"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'checks' / 'check_lonely.py').write_text(
        '"""lonely"""\n',
        encoding='utf-8',
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={'steps': []},
        pre_commit_inventory={'hooks': []},
        justfile_inventory={
            'recipes': [
                {
                    'name': 'section-headers',
                    'commands': [
                        {
                            'command': 'python -m scripts.checks.check_section_headers --check',
                            'tool': 'scripts.checks.check_section_headers',
                        }
                    ],
                }
            ]
        },
    )

    assert inventory['direct_referenced_script_count'] == 1
    assert inventory['covered_script_count'] == 1
    assert inventory['uncovered_check_scripts'] == ['scripts/checks/check_lonely.py']
    assert inventory['uncovered_run_scripts'] == []


def test_collect_script_inventory_marks_githook_entrypoint_scripts_as_covered(tmp_path: Path):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'run' / 'run_docker_shadow_exec.py').write_text(
        '"""shadow exec"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_scoped_pre_commit.py').write_text(
        '"""scoped pre-commit"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_lonely.py').write_text(
        '"""lonely wrapper"""\n',
        encoding='utf-8',
    )

    githooks_root = tmp_path / '.githooks'
    githooks_root.mkdir(parents=True, exist_ok=True)
    (githooks_root / 'pre-commit').write_text(
        '\n'.join(
            [
                "SCOPED_PRE_COMMIT_RUNNER_MODULE = 'scripts.run.run_scoped_pre_commit'",
                "DOCKER_SHADOW_EXEC_MODULE = 'scripts.run.run_docker_shadow_exec'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={'steps': []},
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
    )

    assert inventory['direct_referenced_script_count'] == 2
    assert inventory['covered_script_count'] == 2
    assert inventory['uncovered_run_scripts'] == ['scripts/run/run_lonely.py']


def test_collect_script_inventory_marks_compatibility_wrappers_as_covered(tmp_path: Path):
    for rel_path in (
        'scripts/checks/check_internal_imports.py',
        'scripts/checks/check_layered_defaults.py',
        'scripts/checks/check_openspec_capability_registry.py',
        'scripts/checks/check_tier_dependencies.py',
        'scripts/checks/check_package_import_contracts.py',
        'scripts/checks/check_module_dependency_contracts.py',
        'scripts/checks/check_import_boundary_contracts.py',
        'scripts/checks/check_action_profile_contracts.py',
        'scripts/checks/check_openspec_capability_profiles.py',
        'scripts/checks/check_assembly_dependency_contracts.py',
    ):
        path = tmp_path / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('"""stub"""\n', encoding='utf-8')

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={
            'steps': [
                {
                    'script_paths': [
                        'scripts/checks/check_package_import_contracts.py',
                        'scripts/checks/check_module_dependency_contracts.py',
                        'scripts/checks/check_import_boundary_contracts.py',
                        'scripts/checks/check_action_profile_contracts.py',
                        'scripts/checks/check_openspec_capability_profiles.py',
                        'scripts/checks/check_assembly_dependency_contracts.py',
                    ]
                }
            ]
        },
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
        load_governance_kernel_profile_fn=module.load_governance_kernel_profile,
    )

    assert inventory['uncovered_check_scripts'] == []
    assert inventory['uncovered_run_scripts'] == []


def test_collect_script_inventory_marks_governance_kernel_proof_commands_as_covered(
    monkeypatch,
    tmp_path: Path,
):
    scripts_root = tmp_path / 'scripts'
    (scripts_root / 'checks').mkdir(parents=True, exist_ok=True)
    (scripts_root / 'run').mkdir(parents=True, exist_ok=True)

    (scripts_root / 'checks' / 'check_governance_kernel_bootstrap.py').write_text(
        '"""kernel bootstrap"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'checks' / 'check_lonely.py').write_text(
        '"""lonely"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_universal_gate.py').write_text(
        '"""universal gate"""\n',
        encoding='utf-8',
    )
    (scripts_root / 'run' / 'run_ci_pipeline.py').write_text(
        '\n'.join(
            [
                'ENTRYPOINT = "scripts.run.run_universal_gate"',
                '',
                'def main() -> int:',
                '    return 0',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        module,
        'load_governance_kernel_profile',
        lambda _root=None: {
            'proof_sets': {
                'kernel-bootstrap-validate': {
                    'commands': ['python -m scripts.checks.check_governance_kernel_bootstrap']
                }
            }
        },
    )

    inventory = module._collect_script_inventory(  # noqa: SLF001
        tmp_path,
        policy_inventory={
            'steps': [
                {
                    'script_paths': ['scripts/run/run_ci_pipeline.py'],
                }
            ]
        },
        pre_commit_inventory={'hooks': []},
        justfile_inventory={'recipes': []},
        load_governance_kernel_profile_fn=module.load_governance_kernel_profile,
    )

    assert inventory['direct_referenced_script_count'] == 1
    assert inventory['covered_script_count'] >= 3
    assert inventory['uncovered_check_scripts'] == ['scripts/checks/check_lonely.py']
    assert inventory['uncovered_run_scripts'] == []


def test_check_artifacts_detects_and_clears_drift(tmp_path: Path):
    payload = {
        'generated_at_utc': '2026-03-05T00:00:00+00:00',
        'summary': {'policy_step_count': 0},
        'policy': {'mode_summaries': [], 'steps': []},
        'pre_commit': {'hooks': []},
        'justfile': {'recipes': []},
        'lint_configs': {'files': []},
        'script_coverage': {'uncovered_check_scripts': [], 'uncovered_run_scripts': []},
    }
    markdown = module._render_markdown(payload)  # noqa: SLF001
    output_json = tmp_path / 'quality.json'
    output_md = tmp_path / 'quality.md'
    placeholder_static = tmp_path / 'docs' / '_static' / '.gitkeep'
    placeholder_templates = tmp_path / 'docs' / '_templates' / '.gitkeep'

    # Missing outputs should be treated as drift.
    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=tmp_path,
        )
        == 1
    )

    placeholder_static.parent.mkdir(parents=True, exist_ok=True)
    placeholder_templates.parent.mkdir(parents=True, exist_ok=True)
    placeholder_static.write_text('', encoding='utf-8')
    placeholder_templates.write_text('', encoding='utf-8')
    output_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    output_md.write_text(markdown, encoding='utf-8')
    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=tmp_path,
        )
        == 0
    )


def test_check_artifacts_detects_side_artifact_drift(tmp_path: Path):
    payload = {
        'generated_at_utc': '2026-03-05T00:00:00+00:00',
        'summary': {'policy_step_count': 0},
        'policy': {'mode_summaries': [], 'steps': []},
        'pre_commit': {'hooks': []},
        'justfile': {'recipes': []},
        'lint_configs': {'files': []},
        'script_coverage': {'uncovered_check_scripts': [], 'uncovered_run_scripts': []},
    }
    markdown = module._render_markdown(payload)  # noqa: SLF001
    output_json = tmp_path / 'quality.json'
    output_md = tmp_path / 'quality.md'
    output_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    output_md.write_text(markdown, encoding='utf-8')

    deprecated_json = tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.json'
    deprecated_host = tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.host.md'
    placeholder_static = tmp_path / 'docs' / '_static' / '.gitkeep'
    placeholder_templates = tmp_path / 'docs' / '_templates' / '.gitkeep'

    deprecated_json.parent.mkdir(parents=True, exist_ok=True)
    placeholder_static.parent.mkdir(parents=True, exist_ok=True)
    placeholder_templates.parent.mkdir(parents=True, exist_ok=True)
    deprecated_json.write_text('{}\n', encoding='utf-8')
    deprecated_host.write_text('# legacy\n', encoding='utf-8')
    placeholder_static.write_text('not empty\n', encoding='utf-8')
    placeholder_templates.write_text('', encoding='utf-8')

    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=tmp_path,
        )
        == 1
    )


def test_write_artifacts_normalizes_side_artifacts(tmp_path: Path):
    payload = {
        'generated_at_utc': '2026-03-05T00:00:00+00:00',
        'summary': {'policy_step_count': 0},
        'policy': {'mode_summaries': [], 'steps': []},
        'pre_commit': {'hooks': []},
        'justfile': {'recipes': []},
        'lint_configs': {'files': []},
        'script_coverage': {'uncovered_check_scripts': [], 'uncovered_run_scripts': []},
    }
    markdown = module._render_markdown(payload)  # noqa: SLF001
    output_json = Path('var/reports/quality/quality_tooling_inventory.json')
    output_md = Path('docs/_generated/quality_tooling_inventory.md')

    deprecated_json = tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.json'
    deprecated_host = tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.host.md'
    placeholder_static = tmp_path / 'docs' / '_static' / '.gitkeep'
    placeholder_templates = tmp_path / 'docs' / '_templates' / '.gitkeep'

    deprecated_json.parent.mkdir(parents=True, exist_ok=True)
    placeholder_static.parent.mkdir(parents=True, exist_ok=True)
    placeholder_templates.parent.mkdir(parents=True, exist_ok=True)
    deprecated_json.write_text('{}\n', encoding='utf-8')
    deprecated_host.write_text('# legacy\n', encoding='utf-8')
    placeholder_static.write_text('not empty\n', encoding='utf-8')
    placeholder_templates.write_text('also not empty\n', encoding='utf-8')

    module._write_artifacts(  # noqa: SLF001
        payload=payload,
        markdown=markdown,
        output_json=output_json,
        output_md=output_md,
        root=tmp_path,
    )

    assert (tmp_path / 'var' / 'reports' / 'quality' / 'quality_tooling_inventory.json').exists()
    assert (tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.md').exists()
    assert deprecated_json.exists() is False
    assert deprecated_host.exists() is False
    assert placeholder_static.read_text(encoding='utf-8') == ''
    assert placeholder_templates.read_text(encoding='utf-8') == ''


def test_collect_reserved_output_target_issues_flags_deprecated_paths(tmp_path: Path):
    issues = module._collect_reserved_output_target_issues(  # noqa: SLF001
        output_json=Path('docs/_generated/quality_tooling_inventory.json'),
        output_md=Path('docs/_generated/quality_tooling_inventory.md'),
        root=tmp_path,
    )
    assert issues == [
        'reserved_output_target:output_json:docs/_generated/quality_tooling_inventory.json'
    ]
