"""Tests for scripts.run.run_doc_checks_fast helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.run import run_doc_checks_fast

# ============================================================================
# Tests
# ============================================================================


def _prepare_cli_args(_ctx, **kwargs):
    payload = {
        key: value
        for key, value in kwargs.items()
        if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
    }
    return SimpleNamespace(**payload)


def test_build_auto_optimize_command_includes_required_flags_and_paths():
    command = run_doc_checks_fast._build_auto_optimize_command(  # noqa: SLF001
        ['docs/a.md', 'examples/b.md'],
    )
    assert 'scripts.maintenance.auto_optimize_docs' in command
    assert '--detect-only' in command
    assert '--no-checks' in command
    assert '--fail-on-unfixed' in command
    assert command[-2:] == ['docs/a.md', 'examples/b.md']


def test_run_with_auto_optimize_executes_scan_then_fast_checks(monkeypatch, tmp_path):
    markdown_file = tmp_path / 'docs' / 'a.md'
    markdown_file.parent.mkdir(parents=True, exist_ok=True)
    markdown_file.write_text('# demo\n', encoding='utf-8')

    calls = {
        'commands': [],
        'steps': None,
    }

    monkeypatch.setattr(run_doc_checks_fast, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(run_doc_checks_fast, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_doc_checks_fast,
        '_resolve_markdown_paths',
        lambda _args, _root: [markdown_file],
    )
    monkeypatch.setattr(
        run_doc_checks_fast,
        '_resolve_changed_markdown_rel_paths',
        lambda _args, _root, _md_paths: ['docs/a.md'],
    )
    monkeypatch.setattr(run_doc_checks_fast, 'rel_paths', lambda _root, _paths: ['docs/a.md'])
    monkeypatch.setattr(
        run_doc_checks_fast,
        'partition_docs',
        lambda _root, paths: (paths, []),
    )
    monkeypatch.setattr(
        run_doc_checks_fast,
        'build_doc_check_steps',
        lambda **_kwargs: [{'label': 'fake-step', 'command': ['echo', 'ok']}],
    )
    monkeypatch.setattr(run_doc_checks_fast, 'apply_pythonpath', lambda **_kwargs: {})
    monkeypatch.setattr(run_doc_checks_fast, 'emit_line', lambda _message: None)

    def _fake_run_scan(label, command, cwd, env=None):  # noqa: ANN001
        calls['commands'].append({'label': label, 'command': command, 'cwd': cwd, 'env': env})
        return 0

    def _fake_run_steps(steps, cwd, env, primary_count, max_workers):  # noqa: ANN001
        calls['steps'] = {
            'steps': steps,
            'cwd': cwd,
            'env': env,
            'primary_count': primary_count,
            'max_workers': max_workers,
        }
        return 0

    monkeypatch.setattr(run_doc_checks_fast, 'run_labeled_command', _fake_run_scan)
    monkeypatch.setattr(run_doc_checks_fast, 'run_labeled_steps_partitioned', _fake_run_steps)

    code = run_doc_checks_fast.run(
        ctx=SimpleNamespace(args=[]),
        paths=[],
        base=None,
        head=None,
        doc_jobs=None,
        jobs=3,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        auto_optimize=True,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 0
    assert [call['label'] for call in calls['commands']] == [
        'Check doc registry sync',
        'Check DocOS artifacts',
        'Docs opportunity scan',
    ]
    assert calls['commands'][0]['command'] == run_doc_checks_fast.build_module_command(
        'scripts.docs.generate_ssot_views',
        '--check',
        'docs/a.md',
    )
    assert calls['commands'][1]['command'] == run_doc_checks_fast.build_module_command(
        'scripts.docs.generate_docos_artifacts',
        '--check',
    )
    assert '--detect-only' in calls['commands'][2]['command']
    assert all(call['cwd'] == tmp_path for call in calls['commands'])
    assert calls['steps'] is not None
    assert len(calls['steps']['steps']) == 1
    assert calls['steps']['max_workers'] == 3


def test_run_with_deleted_docs_only_executes_registry_sync_check(monkeypatch, tmp_path):
    calls = []

    monkeypatch.setattr(run_doc_checks_fast, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(run_doc_checks_fast, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_doc_checks_fast, '_resolve_markdown_paths', lambda _args, _root: [])
    monkeypatch.setattr(
        run_doc_checks_fast,
        '_resolve_changed_markdown_rel_paths',
        lambda _args, _root, _md_paths: ['docs/guides/reference/removed.md'],
    )
    monkeypatch.setattr(run_doc_checks_fast, 'apply_pythonpath', lambda **_kwargs: {})
    monkeypatch.setattr(run_doc_checks_fast, 'emit_line', lambda _message: None)
    monkeypatch.setattr(
        run_doc_checks_fast,
        'run_labeled_command',
        lambda label, command, cwd, env=None: (
            calls.append({'label': label, 'command': command, 'cwd': cwd, 'env': env}) or 0
        ),
    )

    code = run_doc_checks_fast.run(
        ctx=SimpleNamespace(args=[]),
        paths=[],
        base=None,
        head=None,
        doc_jobs=None,
        jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        auto_optimize=False,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 0
    assert calls == [
        {
            'label': 'Check doc registry sync',
            'command': run_doc_checks_fast.build_module_command(
                'scripts.docs.generate_ssot_views',
                '--check',
                'docs/guides/reference/removed.md',
            ),
            'cwd': tmp_path,
            'env': {},
        },
        {
            'label': 'Check DocOS artifacts',
            'command': run_doc_checks_fast.build_module_command(
                'scripts.docs.generate_docos_artifacts',
                '--check',
            ),
            'cwd': tmp_path,
            'env': {},
        },
    ]


def test_resolve_primary_step_count_includes_chunked_leading_batches():
    steps = [
        {'label': 'Check markdown line breaks [1/2]', 'command': ['echo', 'line-breaks-1']},
        {'label': 'Check markdown line breaks [2/2]', 'command': ['echo', 'line-breaks-2']},
        {'label': 'Check markdown EOF [1/2]', 'command': ['echo', 'eof-1']},
        {'label': 'Check markdown EOF [2/2]', 'command': ['echo', 'eof-2']},
        {'label': 'Check markdown lint', 'command': ['echo', 'lint']},
    ]

    count = run_doc_checks_fast._resolve_primary_step_count(steps)  # noqa: SLF001

    assert count == 4
