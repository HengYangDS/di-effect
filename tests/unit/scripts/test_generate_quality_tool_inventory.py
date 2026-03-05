"""Tests for scripts.generate.generate_quality_tool_inventory."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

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
            'script_coverage': {
                'uncovered_check_scripts': ['scripts/checks/check_doc_size.py'],
                'uncovered_run_scripts': ['scripts/run/run_docs.py'],
            },
        }
    )
    assert '## Policy Steps' in markdown
    assert '## Pre-commit Hooks' in markdown
    assert '## just Quality Recipes' in markdown
    assert '`scripts/checks/check_doc_size.py`' in markdown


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

    # Missing outputs should be treated as drift.
    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
        )
        == 1
    )

    output_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    output_md.write_text(markdown, encoding='utf-8')
    assert (
        module._check_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
        )
        == 0
    )
