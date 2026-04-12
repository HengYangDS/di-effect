"""Tests for scripts.ops.bootstrap_agentic_team_workspace."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pytest

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_DEFAULT
from scripts.ops import bootstrap_agentic_team_workspace as module
from scripts.ops import bootstrap_agentic_team_workspace_role_matrix as role_matrix_module

# ============================================================================
# Tests
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def test_resolve_role_matrix_output_path_uses_agents_dir_for_default_target(
    monkeypatch,
    tmp_path: Path,
) -> None:
    shared_agents_dir = tmp_path / 'shared-agents'
    monkeypatch.setenv('AGENTS_DIR', str(shared_agents_dir))

    resolved = module._resolve_role_matrix_output_path(  # noqa: SLF001
        tmp_path,
        str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
    )

    assert resolved == shared_agents_dir / 'team' / 'role-matrix.json'


def test_resolve_work_tracking_port_parses_valid_value():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {'DI_EFFECT_YOUTRACK_PORT': '9090'},
        )
        == 9090
    )


def test_resolve_work_tracking_port_falls_back_on_invalid_value():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {'DI_EFFECT_YOUTRACK_PORT': 'invalid'},
        )
        == YOUTRACK_PORT_DEFAULT
    )


def test_resolve_work_tracking_port_prefers_youtrack_mcp_url_port():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {
                'DI_EFFECT_YOUTRACK_PORT': '9090',
                'YOUTRACK_MCP_URL': 'http://work-tracking.internal:18081/mcp',
            },
        )
        == 18081
    )


def test_resolve_work_tracking_port_prefers_canonical_local_youtrack_port():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {
                'DI_EFFECT_YOUTRACK_PORT': '9090',
                'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
            },
        )
        == 9090
    )


def test_resolve_work_tracking_port_uses_scheme_default_when_mcp_url_has_no_port():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {
                'YOUTRACK_MCP_URL': 'https://work-tracking.internal/mcp',
            },
        )
        == 443
    )


def test_resolve_work_tracking_port_returns_zero_for_non_youtrack():
    assert module._resolve_work_tracking_port('gitlab', {}) == 0  # noqa: SLF001


def test_resolve_work_tracking_host_prefers_youtrack_mcp_url_host():
    assert (
        module._resolve_work_tracking_host(  # noqa: SLF001
            'youtrack',
            {
                'YOUTRACK_MCP_URL': 'http://work-tracking.internal:18081/mcp',
            },
        )
        == 'work-tracking.internal'
    )


def test_resolve_work_tracking_host_falls_back_to_default_host():
    assert module._resolve_work_tracking_host('youtrack', {}) == module.DEFAULT_WORK_TRACKING_HOST  # noqa: SLF001


def test_resolve_curated_skills_prefers_csv():
    skills = module._resolve_curated_skills(  # noqa: SLF001
        csv_value='linear,gh-fix-ci',
        list_file=Path('missing.txt'),
    )
    assert skills == ['linear', 'gh-fix-ci']


def test_resolve_curated_skills_reads_file(tmp_path):
    skill_file = tmp_path / 'skills.txt'
    write_text(
        skill_file,
        '# comment\nlinear\nnotion-spec-to-implementation\n',
        encoding='utf-8',
        ensure_parent=True,
    )
    skills = module._resolve_curated_skills(  # noqa: SLF001
        csv_value='',
        list_file=skill_file,
    )
    assert skills == ['linear', 'notion-spec-to-implementation']


def test_resolve_skill_installer_script_scans_xdg_data_home(monkeypatch):
    with TemporaryDirectory(prefix='di-xdg-') as temp_dir:
        xdg_root = Path(temp_dir) / 'xdg'
        installer = (
            xdg_root
            / 'JetBrains'
            / 'PyCharm2025.3'
            / 'aia'
            / 'codex'
            / 'skills'
            / '.system'
            / 'skill-installer'
            / 'scripts'
            / 'install-skill-from-github.py'
        )
        installer.parent.mkdir(parents=True, exist_ok=True)
        installer.write_text('#!/usr/bin/env python\n', encoding='utf-8')
        monkeypatch.setenv('XDG_DATA_HOME', str(xdg_root))
        monkeypatch.delenv('LOCALAPPDATA', raising=False)
        monkeypatch.delenv('APPDATA', raising=False)
        monkeypatch.delenv('DI_EFFECT_SKILL_INSTALLER_SCRIPT', raising=False)

        resolved = module._resolve_skill_installer_script('')  # noqa: SLF001

        assert resolved == installer.resolve()


def test_resolve_skill_installer_script_scans_non_pycharm_jetbrains_product(
    monkeypatch,
):
    with TemporaryDirectory(prefix='di-idea-') as temp_dir:
        xdg_root = Path(temp_dir) / 'xdg'
        installer = (
            xdg_root
            / 'JetBrains'
            / 'IntelliJIdea2025.3'
            / 'aia'
            / 'codex'
            / 'skills'
            / '.system'
            / 'skill-installer'
            / 'scripts'
            / 'install-skill-from-github.py'
        )
        installer.parent.mkdir(parents=True, exist_ok=True)
        installer.write_text('#!/usr/bin/env python\n', encoding='utf-8')
        monkeypatch.setenv('XDG_DATA_HOME', str(xdg_root))
        monkeypatch.delenv('LOCALAPPDATA', raising=False)
        monkeypatch.delenv('APPDATA', raising=False)
        monkeypatch.delenv('DI_EFFECT_SKILL_INSTALLER_SCRIPT', raising=False)

        resolved = module._resolve_skill_installer_script('')  # noqa: SLF001

        assert resolved == installer.resolve()


def test_resolve_skill_installer_script_scans_windows_roaming_fallback(
    monkeypatch,
):
    with TemporaryDirectory(prefix='di-home-') as temp_dir:
        home = Path(temp_dir) / 'home'
        installer = (
            home
            / 'AppData'
            / 'Roaming'
            / 'JetBrains'
            / 'PyCharm2025.3'
            / 'aia'
            / 'codex'
            / 'skills'
            / '.system'
            / 'skill-installer'
            / 'scripts'
            / 'install-skill-from-github.py'
        )
        installer.parent.mkdir(parents=True, exist_ok=True)
        installer.write_text('#!/usr/bin/env python\n', encoding='utf-8')
        monkeypatch.delenv('XDG_DATA_HOME', raising=False)
        monkeypatch.delenv('LOCALAPPDATA', raising=False)
        monkeypatch.delenv('APPDATA', raising=False)
        monkeypatch.delenv('DI_EFFECT_SKILL_INSTALLER_SCRIPT', raising=False)
        monkeypatch.setattr(module.Path, 'home', lambda: home)

        resolved = module._resolve_skill_installer_script('')  # noqa: SLF001

        assert resolved == installer.resolve()


def test_build_curated_skill_install_command_includes_paths():
    command = module._build_curated_skill_install_command(  # noqa: SLF001
        installer_script=Path('/tmp/install.py'),
        skill_names=['linear', 'gh-address-comments'],
        skills_dest='/tmp/skills',
    )
    assert '--repo' in command
    assert 'openai/skills' in command
    assert 'skills/.curated/linear' in command
    assert 'skills/.curated/gh-address-comments' in command
    assert command[-2:] == ['--dest', '/tmp/skills']


def test_load_role_matrix_template_uses_default_when_missing(tmp_path):
    payload = role_matrix_module._load_role_matrix_template(tmp_path / 'missing.json')  # noqa: SLF001
    assert isinstance(payload, dict)
    assert 'roles' in payload
    assert 'spec' in payload['roles']


def test_apply_role_matrix_provider_overrides_rewrites_tracking_tokens():
    payload = {
        'defaults': {'mcp_server_sets': {'coordination': ['work-tracking', 'memory']}},
        'roles': {
            'spec': {'required_mcp_servers': ['youtrack', 'di-effect-runbook']},
            'build': {'required_mcp_servers': ['gitlab', 'filesystem']},
        },
    }
    rendered = role_matrix_module._apply_role_matrix_provider_overrides(  # noqa: SLF001
        payload,
        work_server='gitlab',
    )
    assert rendered['defaults']['mcp_server_sets']['coordination'] == ['gitlab', 'memory']
    assert rendered['roles']['spec']['required_mcp_servers'] == ['gitlab', 'di-effect-runbook']
    assert rendered['roles']['build']['required_mcp_servers'] == ['gitlab', 'filesystem']


def test_resolve_skill_install_root_prefers_explicit_dest(tmp_path):
    root = module._resolve_skill_install_root(  # noqa: SLF001
        installer_script=tmp_path / 'install.py',
        skills_dest=str(tmp_path / 'skills'),
    )
    assert root == (tmp_path / 'skills').resolve()


def test_resolve_mcp_profile_requires_explicit_value(tmp_path):
    with pytest.raises(typer.BadParameter, match='--mcp-profile is required'):
        module._resolve_mcp_profile(None, root=tmp_path)  # noqa: SLF001


def test_resolve_mcp_profile_accepts_alias():
    root = Path(__file__).resolve().parents[3]
    assert module._resolve_mcp_profile('agentic-core', root=root) == 'default'  # noqa: SLF001


def test_build_work_provider_guard_command_require_ready():
    command = module._build_work_provider_guard_command(  # noqa: SLF001
        provider='gitlab',
        mcp_profile='agentic-team-gitlab',
        require_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
    )
    assert command[:2] == [module.sys.executable, 'scripts/run/run_work_tracking_provider.py']
    assert '--provider' in command
    assert 'gitlab' in command
    assert '--mcp-profile' in command
    assert 'agentic-team-gitlab' in command
    assert '--require-ready' in command
    assert '--enforce-single-master' in command
    assert '--disallow-adapter-mode' in command


def test_build_work_provider_guard_command_allows_non_master_adapter_mode():
    command = module._build_work_provider_guard_command(  # noqa: SLF001
        provider='youtrack',
        mcp_profile='agentic-team',
        require_ready=False,
        enforce_single_master_lock=False,
        allow_adapter_work_provider=True,
    )
    assert '--require-ready' not in command
    assert '--allow-non-master' in command
    assert '--allow-adapter-mode' in command


def test_build_work_provider_contract_command():
    command = module._build_work_provider_contract_command()  # noqa: SLF001
    assert command == [
        module.sys.executable,
        '-m',
        'scripts.checks.check_work_tracking_provider_contract',
    ]


def test_run_step_bootstraps_repo_pythonpath(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda **_kwargs: {'PYTHONPATH': str(tmp_path / 'packages' / 'di-effect-tooling' / 'src')},
    )

    def _fake_run_command(command, cwd, env, capture_output, check):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        captured['capture_output'] = capture_output
        captured['check'] = check
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    exit_code = module._run_step(  # noqa: SLF001
        label='bootstrap_check',
        command=['python', '-m', 'di_effect_tooling.mcp', 'paths'],
        cwd=tmp_path,
        dry_run=False,
    )

    assert exit_code == 0
    assert captured['cwd'] == tmp_path
    assert captured['env']['PYTHONPATH'] == str(tmp_path / 'packages' / 'di-effect-tooling' / 'src')
    assert captured['capture_output'] is True
    assert captured['check'] is False


def test_build_provider_next_step_hint_prefers_repo_local_smoke():
    hint = module._build_provider_next_step_hint('youtrack')  # noqa: SLF001
    assert 'just mcp-local-smoke servers=youtrack' in hint
    assert 'run_mcp_cli' not in hint


def test_run_uses_direct_mcp_module_for_install_and_gates(monkeypatch, tmp_path: Path):
    commands = []
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(module, '_resolve_mcp_profile', lambda *_args, **_kwargs: 'agentic-team')
    monkeypatch.setattr(
        module,
        'resolve_work_provider_status',
        lambda *_args, **_kwargs: {'provider': 'youtrack', 'ready': True, 'missing_env': []},
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    def _capture_step(*, label, command, cwd, dry_run, env_overrides=None):  # noqa: ANN001, ARG001
        commands.append((label, list(command)))
        return 0

    monkeypatch.setattr(module, '_run_step', _capture_step)

    exit_code = module.run(
        ctx=None,
        repo_root_path=str(tmp_path),
        env_file=module.DEFAULT_ENV_FILE,
        compose_file=str(module.DEFAULT_COMPOSE_FILE),
        work_provider='youtrack',
        mcp_profile='agentic-team',
        start_work_tracking=False,
        wait_for_work_tracking=False,
        work_tracking_wait_seconds=1,
        require_work_provider_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        run_provider_contract_gate=False,
        install_mcp=True,
        sync_repo_local_mcp=False,
        run_mcp_gates=True,
        write_role_matrix=False,
        role_matrix_template=str(module.DEFAULT_ROLE_MATRIX_TEMPLATE),
        role_matrix_output=str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
        install_curated_skills=False,
        curated_skills='',
        curated_skill_list_file=str(module.DEFAULT_SKILL_LIST_FILE),
        skill_installer_script='',
        skills_dest='',
        dry_run=True,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    mcp_install = next(command for label, command in commands if label == 'mcp_install')
    assert mcp_install[:3] == [module.sys.executable, '-m', 'di_effect_tooling.mcp']
    assert mcp_install[3:] == ['install', '--profile', 'agentic-team', '--pycharm-servers', 'all']
    gate_commands = [command for label, command in commands if label.startswith('mcp_gate_')]
    assert len(gate_commands) == 4
    for gate_command in gate_commands:
        assert gate_command[:3] == [module.sys.executable, '-m', 'di_effect_tooling.mcp']
        assert gate_command[3] == 'gate'


def test_run_syncs_repo_local_mcp_for_selected_profile(monkeypatch, tmp_path: Path):
    commands = []
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(module, '_resolve_mcp_profile', lambda *_args, **_kwargs: 'agentic-team')
    monkeypatch.setattr(
        module,
        'resolve_work_provider_status',
        lambda *_args, **_kwargs: {'provider': 'youtrack', 'ready': True, 'missing_env': []},
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    def _capture_step(*, label, command, cwd, dry_run, env_overrides=None):  # noqa: ANN001, ARG001
        commands.append((label, list(command)))
        return 0

    monkeypatch.setattr(module, '_run_step', _capture_step)

    exit_code = module.run(
        ctx=None,
        repo_root_path=str(tmp_path),
        env_file=module.DEFAULT_ENV_FILE,
        compose_file=str(module.DEFAULT_COMPOSE_FILE),
        work_provider='youtrack',
        mcp_profile='agentic-team',
        start_work_tracking=False,
        wait_for_work_tracking=False,
        work_tracking_wait_seconds=1,
        require_work_provider_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        run_provider_contract_gate=False,
        install_mcp=False,
        sync_repo_local_mcp=True,
        run_mcp_gates=False,
        write_role_matrix=False,
        role_matrix_template=str(module.DEFAULT_ROLE_MATRIX_TEMPLATE),
        role_matrix_output=str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
        install_curated_skills=False,
        curated_skills='',
        curated_skill_list_file=str(module.DEFAULT_SKILL_LIST_FILE),
        skill_installer_script='',
        skills_dest='',
        dry_run=True,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    repo_local_sync = next(command for label, command in commands if label == 'mcp_local_sync')
    assert repo_local_sync == [
        module.sys.executable,
        '-m',
        'scripts.sync.sync_local_mcp_config',
        '--profile',
        'agentic-team',
    ]


def test_run_uses_env_file_values_for_provider_status(monkeypatch, tmp_path: Path):
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.local'
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text(
        (
            'DI_EFFECT_YOUTRACK_URL=http://localhost:8080\n'
            'DI_EFFECT_YOUTRACK_TOKEN=token\n'
            'DI_EFFECT_YOUTRACK_PROJECT=PROJ\n'
            'YOUTRACK_MCP_URL=http://localhost:8080/mcp\n'
        ),
        encoding='utf-8',
    )
    captured = {}
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(module, '_resolve_mcp_profile', lambda *_args, **_kwargs: 'agentic-team')

    def _capture_provider_status(provider, environ=None):  # noqa: ANN001
        captured['provider'] = provider
        captured['environ'] = dict(environ or {})
        return {'provider': 'youtrack', 'ready': True, 'missing_env': []}

    monkeypatch.setattr(module, 'resolve_work_provider_status', _capture_provider_status)
    monkeypatch.setattr(
        module,
        'resolve_work_provider_runtime_probe',
        lambda *_args, **_kwargs: {
            'runtime_ready': True,
            'runtime_checked': True,
            'runtime_endpoint': 'http://localhost:8080/mcp',
            'runtime_detail': 'local endpoint is reachable',
        },
    )
    monkeypatch.setattr(
        module,
        'render_work_provider_runtime_probe_summary',
        lambda payload: str(payload['runtime_detail']),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    exit_code = module.run(
        ctx=None,
        repo_root_path=str(tmp_path),
        env_file=module.DEFAULT_ENV_FILE,
        compose_file=str(module.DEFAULT_COMPOSE_FILE),
        work_provider='youtrack',
        mcp_profile='agentic-team',
        start_work_tracking=False,
        wait_for_work_tracking=False,
        work_tracking_wait_seconds=1,
        require_work_provider_ready=True,
        require_work_provider_runtime=False,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        run_provider_contract_gate=False,
        install_mcp=False,
        sync_repo_local_mcp=False,
        run_mcp_gates=False,
        write_role_matrix=False,
        role_matrix_template=str(module.DEFAULT_ROLE_MATRIX_TEMPLATE),
        role_matrix_output=str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
        install_curated_skills=False,
        curated_skills='',
        curated_skill_list_file=str(module.DEFAULT_SKILL_LIST_FILE),
        skill_installer_script='',
        skills_dest='',
        dry_run=True,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert captured['provider'] == 'youtrack'
    assert captured['environ']['DI_EFFECT_YOUTRACK_TOKEN'] == 'token'
    assert captured['environ']['YOUTRACK_MCP_URL'] == 'http://localhost:8080/mcp'


def test_run_fails_when_runtime_requirement_is_unreachable(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(module, '_resolve_mcp_profile', lambda *_args, **_kwargs: 'agentic-team')
    monkeypatch.setattr(
        module,
        'resolve_work_provider_status',
        lambda *_args, **_kwargs: {'provider': 'youtrack', 'ready': True, 'missing_env': []},
    )
    monkeypatch.setattr(
        module,
        'resolve_work_provider_runtime_probe',
        lambda *_args, **_kwargs: {
            'runtime_ready': False,
            'runtime_checked': True,
            'runtime_endpoint': 'http://localhost:8080/mcp',
            'runtime_detail': 'local endpoint refused the connection',
        },
    )
    monkeypatch.setattr(
        module,
        'render_work_provider_runtime_probe_summary',
        lambda payload: str(payload['runtime_detail']),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    exit_code = module.run(
        ctx=None,
        repo_root_path=str(tmp_path),
        env_file=module.DEFAULT_ENV_FILE,
        compose_file=str(module.DEFAULT_COMPOSE_FILE),
        work_provider='youtrack',
        mcp_profile='agentic-team',
        start_work_tracking=False,
        wait_for_work_tracking=False,
        work_tracking_wait_seconds=1,
        require_work_provider_ready=True,
        require_work_provider_runtime=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        run_provider_contract_gate=False,
        install_mcp=False,
        sync_repo_local_mcp=False,
        run_mcp_gates=False,
        write_role_matrix=False,
        role_matrix_template=str(module.DEFAULT_ROLE_MATRIX_TEMPLATE),
        role_matrix_output=str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
        install_curated_skills=False,
        curated_skills='',
        curated_skill_list_file=str(module.DEFAULT_SKILL_LIST_FILE),
        skill_installer_script='',
        skills_dest='',
        dry_run=False,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1


def test_run_falls_back_to_tools_example_env_for_compose(monkeypatch, tmp_path: Path):
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    example_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    example_env.parent.mkdir(parents=True, exist_ok=True)
    example_env.write_text('DI_EFFECT_YOUTRACK_PORT=18081\n', encoding='utf-8')
    commands = []

    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(module, '_resolve_mcp_profile', lambda *_args, **_kwargs: 'agentic-team')
    monkeypatch.setattr(
        module,
        'resolve_work_provider_status',
        lambda *_args, **_kwargs: {'provider': 'youtrack', 'ready': True, 'missing_env': []},
    )
    monkeypatch.setattr(module, '_check_executable', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    def _capture_step(*, label, command, cwd, dry_run, env_overrides=None):  # noqa: ANN001, ARG001
        commands.append((label, list(command)))
        return 0

    monkeypatch.setattr(module, '_run_step', _capture_step)

    exit_code = module.run(
        ctx=None,
        repo_root_path=str(tmp_path),
        env_file=module.DEFAULT_ENV_FILE,
        compose_file='docker-compose.yml',
        work_provider='youtrack',
        mcp_profile='agentic-team',
        start_work_tracking=True,
        wait_for_work_tracking=True,
        work_tracking_wait_seconds=1,
        require_work_provider_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        run_provider_contract_gate=False,
        install_mcp=False,
        run_mcp_gates=False,
        write_role_matrix=False,
        role_matrix_template=str(module.DEFAULT_ROLE_MATRIX_TEMPLATE),
        role_matrix_output=str(module.DEFAULT_ROLE_MATRIX_OUTPUT),
        install_curated_skills=False,
        curated_skills='',
        curated_skill_list_file=str(module.DEFAULT_SKILL_LIST_FILE),
        skill_installer_script='',
        skills_dest='',
        dry_run=True,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert commands
    compose_up = next(command for label, command in commands if label == 'work_tracking_up')
    assert '--env-file' in compose_up
    assert str(example_env) in compose_up
