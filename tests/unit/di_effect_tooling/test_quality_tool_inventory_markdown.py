"""Tests for di_effect_tooling.repo.quality_tool_inventory_markdown."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo import quality_tool_inventory_markdown as module

# ============================================================================
# Tests
# ============================================================================


def test_render_markdown_contains_key_sections():
    markdown = module.render_quality_tool_inventory_markdown(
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
                'principle_count': 2,
                'principle_backend_count': 4,
                'active_principle_backend_count': 2,
                'adapted_principle_backend_count': 1,
                'excepted_principle_backend_count': 1,
                'missing_principle_backend_count': 0,
                'principle_backend_coverage_pct': 100.0,
                'fully_covered_principle_count': 1,
                'excepted_principle_count': 1,
                'partially_covered_principle_count': 0,
                'uncovered_principle_count': 0,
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
            'principle_tool_backends': {
                'summary': {
                    'principle_count': 2,
                    'declared_backend_count': 4,
                    'active_backend_count': 2,
                    'adapted_backend_count': 1,
                    'excepted_backend_count': 1,
                    'missing_backend_count': 0,
                    'backend_coverage_pct': 100.0,
                    'fully_covered_principle_count': 1,
                    'excepted_principle_count': 1,
                    'partially_covered_principle_count': 0,
                    'uncovered_principle_count': 0,
                },
                'backends': [
                    {
                        'id': 'import-linter',
                        'state': 'active',
                        'principle_ids': ['structural-compression', 'tool-first'],
                        'observed_tool_tokens': ['scripts.run.run_import_linter'],
                        'observed_repo_paths': [
                            'scripts/run/run_import_linter.py',
                            '.config/lint/python/import-linter.ini',
                        ],
                    },
                    {
                        'id': 'pytest',
                        'state': 'adapted',
                        'principle_ids': ['tool-first'],
                        'observed_tool_tokens': [],
                        'observed_repo_paths': ['scripts/run/run_tests.py'],
                        'exception_ids': [],
                    },
                    {
                        'id': 'semgrep',
                        'state': 'excepted',
                        'principle_ids': ['tool-first'],
                        'observed_tool_tokens': [],
                        'observed_repo_paths': [],
                        'exception_ids': ['tool-first.external-backend-adoption'],
                    },
                    {
                        'id': 'vale',
                        'state': 'active',
                        'principle_ids': ['semantic-fidelity'],
                        'observed_tool_tokens': ['scripts.run.run_vale'],
                        'observed_repo_paths': ['scripts/run/run_vale.py'],
                        'exception_ids': [],
                    },
                ],
                'principles': [
                    {
                        'id': 'tool-first',
                        'status': 'excepted',
                        'coverage_pct': 100.0,
                        'active_backends': ['import-linter'],
                        'adapted_backends': ['pytest'],
                        'excepted_backends': ['semgrep'],
                        'missing_backends': [],
                    },
                    {
                        'id': 'semantic-fidelity',
                        'status': 'covered',
                        'coverage_pct': 100.0,
                        'active_backends': ['vale'],
                        'adapted_backends': [],
                        'excepted_backends': [],
                        'missing_backends': [],
                    },
                ],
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
    assert '## Principle Backend Coverage' in markdown
    assert '## Tool Stack Posture' in markdown
    assert '## Pre-commit Hooks' in markdown
    assert '## just Quality Recipes' in markdown
    assert '- **Last Updated**:' not in markdown
    assert '- Generated at (UTC):' not in markdown
    assert '| `glab` | `validator` | `gitlab-pipelines` | `gitlab-ci` | 2 | yes | no |' in markdown
    assert (
        '| `semgrep` | `excepted` | `tool-first` | `` | `` | `tool-first.external-backend-adoption` |'
        in markdown
    )
    assert (
        '| `tool-first` | `excepted` | 100.0% | `import-linter` | `pytest` | `semgrep` | `` |'
        in markdown
    )
    assert '| `agentic` | `primary` | `default` | yes |' in markdown
    assert '`scripts/checks/check_doc_size.py`' in markdown


def test_render_markdown_includes_delegated_launcher_profiles():
    markdown = module.render_quality_tool_inventory_markdown(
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
