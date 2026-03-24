"""Tests for scripts.maintenance.capture_runtime_process_inventory."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import capture_runtime_process_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_parse_services_deduplicates_and_strips():
    services = module._parse_services(' runtime, gate-ci,gate-ci , gate-docs ')  # noqa: SLF001
    assert services == ['runtime', 'gate-ci', 'gate-docs']


def test_parse_ps_output_parses_pid_rows():
    rows = module._parse_ps_output(  # noqa: SLF001
        'PID PPID COMMAND COMMAND\n1 0 python python -m app\n7 1 sh sh -lc run\n',
        max_rows=10,
    )
    assert len(rows) == 2
    assert rows[0]['pid'] == 1
    assert rows[0]['ppid'] == 0
    assert rows[0]['command'] == 'python'
    assert rows[1]['argv'] == 'sh -lc run'


def test_run_falls_back_to_tools_example_env_file(monkeypatch, tmp_path):
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    example_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    example_env.parent.mkdir(parents=True, exist_ok=True)
    example_env.write_text('A=1\n', encoding='utf-8')
    captured = []

    def _fake_collect(**kwargs):  # noqa: ANN003
        captured.append(kwargs['env_file'])
        return {'running': True, 'exec_exit_code': 0}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_service_inventory', _fake_collect)
    monkeypatch.setattr(module, '_write_json', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            compose_file='docker-compose.yml',
            env_file=module._DEFAULTS.env_file,
            project_name='demo',
            services='runtime',
            report_path='inventory.json',
            docker_timeout_seconds=10,
            max_processes_per_service=10,
            require_running=True,
        )
    )

    assert code == 0
    assert captured == [example_env]
