"""Tests for scripts.run.run_mcp_smoke."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_mcp_smoke

# ============================================================================
# Tests
# ============================================================================


def test_normalize_remainder_drops_run_and_separator():
    assert run_mcp_smoke._normalize_remainder(['run', '--', '--use-ai-config']) == [  # noqa: SLF001
        '--use-ai-config'
    ]


def test_build_command_targets_canonical_mcp_smoke_module():
    command = run_mcp_smoke._build_command(['--servers', 'openspec'])  # noqa: SLF001
    assert command == [
        run_mcp_smoke.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--servers',
        'openspec',
    ]


def test_extract_diff_scope_options_removes_wrapper_flags():
    remainder, required_from_diff, base, head = run_mcp_smoke._extract_diff_scope_options(  # noqa: SLF001
        [
            '--use-ai-config',
            '--required-services-from-diff',
            '--base',
            'abc123',
            '--head=def456',
        ]
    )

    assert remainder == ['--use-ai-config']
    assert required_from_diff is True
    assert base == 'abc123'
    assert head == 'def456'


def test_run_applies_repo_pythonpath_before_subprocess(monkeypatch):
    captured = {}

    def _fake_apply_pythonpath(*, root):  # noqa: ANN001
        captured['root'] = root
        return {'PYTHONPATH': 'repo'}

    def _fake_run_command(command, *, cwd, env, check):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        captured['check'] = check
        return type('Result', (), {'returncode': 0})()

    monkeypatch.setattr(run_mcp_smoke, 'apply_pythonpath', _fake_apply_pythonpath)
    monkeypatch.setattr(run_mcp_smoke, 'run_command', _fake_run_command)

    exit_code = run_mcp_smoke._run(['--use-ai-config', '--servers', 'openspec'])  # noqa: SLF001

    assert exit_code == 0
    assert captured['root'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['cwd'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['env'] == {'PYTHONPATH': 'repo'}
    assert captured['check'] is False
    assert captured['command'] == [
        run_mcp_smoke.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--use-ai-config',
        '--servers',
        'openspec',
    ]


def test_run_resolves_required_servers_from_diff(monkeypatch):
    captured = {}
    messages = []

    def _fake_apply_pythonpath(*, root):  # noqa: ANN001
        captured['root'] = root
        return {'PYTHONPATH': 'repo'}

    def _fake_run_command(command, *, cwd, env, check):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        captured['check'] = check
        return type('Result', (), {'returncode': 0})()

    monkeypatch.setattr(
        run_mcp_smoke,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py',
            'openspec/changes/ci-arm64-tooling/.openspec.yaml',
        ],
    )
    monkeypatch.setattr(run_mcp_smoke, 'apply_pythonpath', _fake_apply_pythonpath)
    monkeypatch.setattr(run_mcp_smoke, 'run_command', _fake_run_command)
    monkeypatch.setattr(run_mcp_smoke, 'emit_line', messages.append)

    exit_code = run_mcp_smoke._run(  # noqa: SLF001
        ['--use-ai-config', '--required-services-from-diff', '--base', 'base', '--head', 'head']
    )

    assert exit_code == 0
    assert messages == ['MCP smoke diff scope: required services: openspec, youtrack.']
    assert captured['root'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['cwd'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['env'] == {'PYTHONPATH': 'repo'}
    assert captured['check'] is False
    assert captured['command'] == [
        run_mcp_smoke.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--use-ai-config',
        '--servers',
        'openspec,youtrack',
    ]


def test_run_skips_when_diff_requires_no_services(monkeypatch):
    messages = []

    monkeypatch.setattr(run_mcp_smoke, 'git_changed_files', lambda *_args, **_kwargs: ['README.md'])
    monkeypatch.setattr(run_mcp_smoke, 'emit_line', messages.append)
    monkeypatch.setattr(
        run_mcp_smoke,
        'run_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected subprocess')),
    )

    exit_code = run_mcp_smoke._run(['--required-services-from-diff'])  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['MCP smoke skipped: no MCP-sensitive service changes.']


def test_run_rejects_explicit_servers_with_diff_scope(monkeypatch):
    messages = []

    monkeypatch.setattr(run_mcp_smoke, 'emit_line', messages.append)

    exit_code = run_mcp_smoke._run(  # noqa: SLF001
        ['--required-services-from-diff', '--servers', 'openspec']
    )

    assert exit_code == 2
    assert messages == [
        'MCP smoke error: cannot combine --required-services-from-diff with --servers.'
    ]


def test_run_errors_when_diff_cannot_be_resolved(monkeypatch):
    messages = []

    monkeypatch.setattr(run_mcp_smoke, 'git_changed_files', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mcp_smoke, 'emit_line', messages.append)

    exit_code = run_mcp_smoke._run(['--required-services-from-diff'])  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'MCP smoke error: unable to resolve changed files from git for diff-scoped services.'
    ]
