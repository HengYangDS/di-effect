"""Tests for the workspace MCP smoke command surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.mcp.runtime.operations.smoke_command as module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._json import load_jsonl_documents
from tests._namespace import TestNamespace
from tests._namespace import command_result
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _mcp_venv_python(root: Path, layout: TestNamespace) -> Path:
    venv_path = module.resolve_venv_path(
        root,
        'mcp',
        var_dirname=layout.var_dirname,
        venv_dirname=layout.venv_dirname,
    )
    if module.sys.platform.startswith('win'):
        return venv_path / 'Scripts' / 'python.exe'
    return venv_path / 'bin' / 'python'


# ============================================================================
# Tests
# ============================================================================


def test_run_records_mcp_smoke_evidence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'load_repo_layout',
        lambda root: TestNamespace(var_dirname='var', venv_dirname='venvs'),
    )
    monkeypatch.setattr(
        module,
        'load_mcp_runtime_spec',
        lambda root: TestNamespace(default_timeout=11),
    )
    monkeypatch.setattr(
        module,
        'resolve_config',
        lambda **_kwargs: ({'mcpServers': {'openspec': {}}}, str(tmp_path), 'mcp-python'),
    )
    monkeypatch.setattr(
        module,
        'run_smoke_sync',
        lambda *_args, **_kwargs: [{'name': 'openspec', 'ok': True}],
    )

    code = module._run_mcp_smoke(  # noqa: SLF001
        RuntimeNamespace(
            repo_root_path='',
            mcp_config='',
            use_ai_config=True,
            python_cmd='python',
            mcp_python='mcp-python',
            ensure_venv_flag=True,
            servers=['openspec'],
            timeout_seconds=None,
        )
    )

    assert code == 0
    event = cast(
        'dict[str, object]', load_jsonl_documents(tmp_path / 'var/tools/mcp/events.jsonl')[0]
    )
    assert event['event'] == 'mcp_smoke'
    assert event['ok'] is True
    assert event['servers'] == ['openspec']
    assert captured[-1].startswith('MCP smoke summary: status=pass')


def test_smoke_event_compacts_results_without_losing_diagnostics(tmp_path: Path) -> None:
    module._append_smoke_event(  # noqa: SLF001
        tmp_path,
        [
            {
                'name': 'openspec',
                'ok': False,
                'errlog': 'var/tools/mcp/openspec.errlog',
                'error': 'OpenSpec failed',
                'tools': ('openspec', 'spec_bridge_status'),
                'result': {'content': [{'text': 'x' * 1_000_000}]},
            }
        ],
    )

    event = cast(
        'dict[str, object]', load_jsonl_documents(tmp_path / 'var/tools/mcp/events.jsonl')[0]
    )
    results = cast('list[dict[str, object]]', event['results'])

    assert results == [
        {
            'name': 'openspec',
            'ok': False,
            'errlog': 'var/tools/mcp/openspec.errlog',
            'error': 'OpenSpec failed',
            'tools': ['openspec', 'spec_bridge_status'],
        }
    ]


def test_ensure_venv_reexecs_in_repo_mcp_venv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    layout = TestNamespace(var_dirname='var', venv_dirname='venvs')
    venv_python = _mcp_venv_python(tmp_path, layout)
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text('', encoding='utf-8')
    commands: list[tuple[object, dict[str, object]]] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_repo_layout', lambda root: layout)
    monkeypatch.setattr(
        module,
        'load_mcp_runtime_spec',
        lambda root: TestNamespace(default_timeout=11),
    )
    monkeypatch.setattr(
        module,
        '_resolve_client_mcp_python',
        lambda *_args, **_kwargs: str(venv_python),
    )
    monkeypatch.setattr(
        module,
        'resolve_config',
        lambda **_kwargs: ({'mcpServers': {'openspec': {}}}, str(tmp_path), str(venv_python)),
    )
    monkeypatch.setattr(module, '_current_process_has_mcp_runtime', lambda: True)
    monkeypatch.setattr(
        module,
        'run_smoke_sync',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('not re-executed')),
    )

    def fake_run_command(command: object, **kwargs: object) -> object:
        commands.append((command, kwargs))
        return command_result(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    code = module._run_mcp_smoke(  # noqa: SLF001
        RuntimeNamespace(
            repo_root_path='',
            mcp_config='.ai/mcp/mcp.json',
            use_ai_config=False,
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=True,
            servers=['openspec'],
            timeout_seconds=None,
        )
    )

    assert code == 0
    assert commands
    command, kwargs = commands[0]
    command_args = cast('list[str]', command)
    assert command_args[:4] == [
        'di-effect',
        'workspace',
        'mcp',
        'smoke',
    ]
    assert command_args[command_args.index('--mcp-python') + 1] == str(venv_python)
    assert kwargs['cwd'] == tmp_path
    assert kwargs['env']['DI_EFFECT_PYTHON'] == str(venv_python)
    assert kwargs['env']['DI_EFFECT_ALLOW_EXTERNAL_PYTHON'] == '1'
    assert kwargs['env'][module._IN_MCP_VENV_ENV] == '1'  # noqa: SLF001


def test_run_uses_runtime_default_servers_when_unspecified(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'load_repo_layout',
        lambda root: TestNamespace(var_dirname='var', venv_dirname='venvs'),
    )
    monkeypatch.setattr(
        module,
        'load_mcp_runtime_spec',
        lambda root: TestNamespace(
            default_timeout=11,
            default_server_names=('di-effect-ssot', 'openspec'),
        ),
    )
    monkeypatch.setattr(
        module,
        'resolve_config',
        lambda **_kwargs: (
            {'mcpServers': {'di-effect-ssot': {}, 'openspec': {}, 'github': {}}},
            str(tmp_path),
            'mcp-python',
        ),
    )

    def fake_run_smoke_sync(*args: object, **kwargs: object) -> object:
        captured['server_names'] = args[3]
        return [{'name': 'di-effect-ssot', 'ok': True}, {'name': 'openspec', 'ok': True}]

    monkeypatch.setattr(module, 'run_smoke_sync', fake_run_smoke_sync)

    code = module._run_mcp_smoke(  # noqa: SLF001
        RuntimeNamespace(
            repo_root_path='',
            mcp_config='.ai/mcp/mcp.json',
            use_ai_config=False,
            python_cmd='python',
            mcp_python='mcp-python',
            ensure_venv_flag=False,
            servers=None,
            timeout_seconds=None,
        )
    )

    assert code == 0
    assert captured['server_names'] == ['di-effect-ssot', 'openspec']


def test_emit_summary_includes_failed_tool_payload_detail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = capture_emit_lines(monkeypatch, module)

    module._emit_summary(  # noqa: SLF001
        [
            {
                'name': 'openspec',
                'ok': False,
                'result': {
                    'content': [
                        {
                            'text': (
                                '{"exit_code":1,'
                                '"command":["npx","--yes","@fission-ai/openspec"],'
                                '"stderr":"OpenSpec failed"}'
                            )
                        }
                    ]
                },
            }
        ],
        failed=('openspec',),
        config_path='.ai/mcp/mcp.json',
        python_path='var/venvs/mcp/bin/python',
    )

    assert captured[0] == 'MCP smoke openspec: fail'
    assert captured[1].startswith('MCP smoke openspec detail: exit_code=1; command=npx')
    assert 'stderr=OpenSpec failed' in captured[1]


def test_current_process_runtime_probe_requires_full_client_stack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requested: list[str] = []

    def fake_find_spec(module_name: str) -> object:
        requested.append(module_name)
        if module_name == 'mcp.client.stdio':
            return None
        return object()

    monkeypatch.setattr(module.importlib.util, 'find_spec', fake_find_spec)

    assert module._current_process_has_mcp_runtime() is False  # noqa: SLF001
    assert requested == ['anyio', 'mcp', 'mcp.client.session', 'mcp.client.stdio']


def test_candidate_runtime_probe_requires_smoke_client_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_run_command(command: object, **kwargs: object) -> object:
        captured['command'] = command
        captured['kwargs'] = kwargs
        return command_result(returncode=0)

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    assert module._candidate_has_smoke_runtime(Path('/venv/bin/python')) is True  # noqa: SLF001
    command_args = cast('list[str]', captured['command'])
    probe = command_args[2]
    kwargs = cast('dict[str, object]', captured['kwargs'])
    assert 'import anyio' in probe
    assert 'import mcp.client.session' in probe
    assert 'import mcp.client.stdio' in probe
    assert kwargs['capture_output'] is True
    assert kwargs['check'] is False


def test_server_names_accepts_repeated_and_comma_values() -> None:
    assert module._server_names(['openspec,di-effect-ssot', 'openspec']) == (  # noqa: SLF001
        'openspec',
        'di-effect-ssot',
    )
