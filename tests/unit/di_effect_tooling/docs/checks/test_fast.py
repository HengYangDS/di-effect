"""Tests for ``di_effect_tooling.docs.checks.fast``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.fast as docs_checks_fast
from tests._namespace import TestNamespace
from tests._tooling_output_capture import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_auto_optimize_command_includes_required_flags_and_paths() -> None:
    command = docs_checks_fast._build_auto_optimize_command(  # noqa: SLF001
        ['docs/a.md', 'examples/b.md'],
    )
    assert command == [
        *docs_checks_fast.build_docs_automation_command(
            apply=False,
            checks=False,
            fail_on_unfixed=True,
        ),
        'docs/a.md',
        'examples/b.md',
    ]


def test_run_fast_doc_checks_with_auto_optimize_executes_scan_then_fast_checks(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    markdown_file = tmp_path / 'docs' / 'a.md'
    markdown_file.parent.mkdir(parents=True, exist_ok=True)
    markdown_file.write_text('# demo\n', encoding='utf-8')

    calls = {
        'commands': [],
        'steps': None,
    }
    args = TestNamespace(
        paths=[],
        base=None,
        head=None,
        doc_jobs=None,
        jobs=3,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        auto_optimize=True,
    )

    monkeypatch.setattr(
        docs_checks_fast,
        '_resolve_markdown_paths',
        lambda _args, _root: [markdown_file],
    )
    monkeypatch.setattr(
        docs_checks_fast,
        '_resolve_changed_markdown_rel_paths',
        lambda _args, _root, _md_paths: ['docs/a.md'],
    )
    monkeypatch.setattr(docs_checks_fast, 'rel_paths', lambda _root, _paths: ['docs/a.md'])
    monkeypatch.setattr(
        docs_checks_fast,
        'partition_docs',
        lambda _root, paths: (paths, []),
    )
    monkeypatch.setattr(
        docs_checks_fast,
        'build_doc_check_steps',
        lambda _request: [{'label': 'fake-step', 'command': ['echo', 'ok']}],
    )
    monkeypatch.setattr(docs_checks_fast, 'apply_pythonpath', lambda **_kwargs: {})
    silence_emit_lines(monkeypatch, docs_checks_fast)

    def _fake_run_scan(label: object, command: object, cwd: object, env: object = None) -> int:  # noqa: ANN001
        calls['commands'].append({'label': label, 'command': command, 'cwd': cwd, 'env': env})
        return 0

    def _fake_run_steps(
        steps: object, cwd: object, env: object, primary_count: object, max_workers: object
    ) -> int:  # noqa: ANN001
        calls['steps'] = {
            'steps': steps,
            'cwd': cwd,
            'env': env,
            'primary_count': primary_count,
            'max_workers': max_workers,
        }
        return 0

    monkeypatch.setattr(docs_checks_fast, 'run_labeled_command', _fake_run_scan)
    monkeypatch.setattr(docs_checks_fast, 'run_labeled_steps_partitioned', _fake_run_steps)

    code = docs_checks_fast.run_fast_doc_checks(args, root=tmp_path)

    assert code == 0
    assert [call['label'] for call in calls['commands']] == [
        'Check docs structure boundaries',
        'Check doc registry sync',
        'Check DocOS relation integrity',
        'Check DocOS artifacts',
        'Docs opportunity scan',
    ]
    assert (
        calls['commands'][0]['command']
        == docs_checks_fast.build_docs_structure_boundary_steps()[0]['command']
    )
    assert calls['commands'][1]['command'] == docs_checks_fast.build_module_command(
        'di_effect_tooling.docs.docos.registry.cli.sync',
        '--check',
        'docs/a.md',
    )
    assert calls['commands'][2]['command'] == docs_checks_fast.build_module_command(
        'di_effect_tooling.docs.checks.commands.governance',
        'relation-integrity',
    )
    assert calls['commands'][3]['command'] == docs_checks_fast.build_module_command(
        'di_effect_tooling.docs.artifacts.control',
        '--check',
    )
    assert '--detect-only' in calls['commands'][4]['command']
    assert all(call['cwd'] == tmp_path for call in calls['commands'])
    assert calls['steps'] is not None
    assert len(calls['steps']['steps']) == 1
    assert calls['steps']['max_workers'] == 3


def test_run_fast_doc_checks_defaults_to_serial_steps_in_docker_gate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    markdown_file = tmp_path / 'docs' / 'a.md'
    markdown_file.parent.mkdir(parents=True, exist_ok=True)
    markdown_file.write_text('# demo\n', encoding='utf-8')
    calls = {}
    args = TestNamespace(
        paths=[],
        base=None,
        head=None,
        doc_jobs=None,
        jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        auto_optimize=False,
    )

    monkeypatch.setattr(
        docs_checks_fast,
        '_resolve_markdown_paths',
        lambda _args, _root: [markdown_file],
    )
    monkeypatch.setattr(
        docs_checks_fast,
        '_resolve_changed_markdown_rel_paths',
        lambda _args, _root, _md_paths: ['docs/a.md'],
    )
    monkeypatch.setattr(docs_checks_fast, 'rel_paths', lambda _root, _paths: ['docs/a.md'])
    monkeypatch.setattr(docs_checks_fast, 'partition_docs', lambda _root, paths: (paths, []))
    monkeypatch.setattr(
        docs_checks_fast,
        'build_doc_check_steps',
        lambda _request: [{'label': 'fake-step', 'command': ['echo', 'ok']}],
    )
    monkeypatch.setattr(docs_checks_fast, 'apply_pythonpath', lambda **_kwargs: {})
    silence_emit_lines(monkeypatch, docs_checks_fast)
    monkeypatch.setattr(
        docs_checks_fast,
        'run_labeled_command',
        lambda *_args, **_kwargs: 0,
    )
    monkeypatch.setattr(
        docs_checks_fast,
        'get_env_bool',
        lambda name, default=False: True if name == 'DI_EFFECT_IN_DOCKER_GATE' else default,
    )

    def _fake_run_steps(
        steps: object, cwd: object, env: object, primary_count: object, max_workers: object
    ) -> int:  # noqa: ANN001
        calls['max_workers'] = max_workers
        return 0

    monkeypatch.setattr(docs_checks_fast, 'run_labeled_steps_partitioned', _fake_run_steps)

    code = docs_checks_fast.run_fast_doc_checks(args, root=tmp_path)

    assert code == 0
    assert calls['max_workers'] == 1


def test_run_fast_doc_checks_with_deleted_docs_only_executes_registry_sync_check(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    args = TestNamespace(
        paths=[],
        base=None,
        head=None,
        doc_jobs=None,
        jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        auto_optimize=False,
    )

    monkeypatch.setattr(docs_checks_fast, '_resolve_markdown_paths', lambda _args, _root: [])
    monkeypatch.setattr(
        docs_checks_fast,
        '_resolve_changed_markdown_rel_paths',
        lambda _args, _root, _md_paths: ['docs/guides/reference/removed.md'],
    )
    monkeypatch.setattr(docs_checks_fast, 'apply_pythonpath', lambda **_kwargs: {})
    silence_emit_lines(monkeypatch, docs_checks_fast)
    monkeypatch.setattr(
        docs_checks_fast,
        'run_labeled_command',
        lambda label, command, cwd, env=None: (
            calls.append({'label': label, 'command': command, 'cwd': cwd, 'env': env}) or 0
        ),
    )

    code = docs_checks_fast.run_fast_doc_checks(args, root=tmp_path)

    assert code == 0
    assert calls == [
        {
            'label': 'Check docs structure boundaries',
            'command': docs_checks_fast.build_docs_structure_boundary_steps()[0]['command'],
            'cwd': tmp_path,
            'env': {},
        },
        {
            'label': 'Check doc registry sync',
            'command': docs_checks_fast.build_module_command(
                'di_effect_tooling.docs.docos.registry.cli.sync',
                '--check',
                'docs/guides/reference/removed.md',
            ),
            'cwd': tmp_path,
            'env': {},
        },
        {
            'label': 'Check DocOS relation integrity',
            'command': docs_checks_fast.build_module_command(
                'di_effect_tooling.docs.checks.commands.governance',
                'relation-integrity',
            ),
            'cwd': tmp_path,
            'env': {},
        },
        {
            'label': 'Check DocOS artifacts',
            'command': docs_checks_fast.build_module_command(
                'di_effect_tooling.docs.artifacts.control',
                '--check',
            ),
            'cwd': tmp_path,
            'env': {},
        },
    ]


def test_resolve_primary_step_count_includes_chunked_leading_batches() -> None:
    steps = [
        {'label': 'Check markdown line breaks [1/2]', 'command': ['echo', 'line-breaks-1']},
        {'label': 'Check markdown line breaks [2/2]', 'command': ['echo', 'line-breaks-2']},
        {'label': 'Check markdown EOF [1/2]', 'command': ['echo', 'eof-1']},
        {'label': 'Check markdown EOF [2/2]', 'command': ['echo', 'eof-2']},
        {'label': 'Check markdown lint', 'command': ['echo', 'lint']},
    ]

    count = docs_checks_fast._resolve_primary_step_count(steps)  # noqa: SLF001

    assert count == 4


def test_build_doc_registry_sync_command_normalizes_dot_prefixed_paths() -> None:
    command = docs_checks_fast._build_doc_registry_sync_command(  # noqa: SLF001
        ['./docs/guides/reference/demo.md', './.githooks/pre-commit'],
    )

    assert command == docs_checks_fast.build_module_command(
        'di_effect_tooling.docs.docos.registry.cli.sync',
        '--check',
        'docs/guides/reference/demo.md',
    )


def test_collect_changed_markdown_rel_paths_normalizes_dot_prefixed_git_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        docs_checks_fast,
        'git_changed_files',
        lambda _root, _base, _head: [  # noqa: ANN001
            './docs/guides/reference/demo.md',
            './docs/translation-backup-cn/demo.md',
            './README.md',
        ],
    )

    changed = docs_checks_fast._collect_changed_markdown_rel_paths(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert changed == [
        'README.md',
        'docs/guides/reference/demo.md',
    ]
