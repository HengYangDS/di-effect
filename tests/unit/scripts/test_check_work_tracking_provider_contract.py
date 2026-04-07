"""Tests for scripts.checks.check_work_tracking_provider_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_work_tracking_provider_contract as module

# ============================================================================
# Helpers
# ============================================================================


class _FakeAssembly(object):
    """Minimal MCP assembly stub for provider-contract tests."""

    def __init__(self, selection_by_profile):
        self.contract_profiles = tuple(selection_by_profile.keys())
        self._selection_by_profile = dict(selection_by_profile)

    def profile_provider_selection(self, profile):
        return {'work_tracking': self._selection_by_profile[str(profile)]}


def _required_env(provider):
    mapping = {
        'gitlab': (
            'DI_EFFECT_GITLAB_URL',
            'DI_EFFECT_GITLAB_TOKEN',
            'DI_EFFECT_GITLAB_PROJECT_ID',
        ),
        'youtrack': (
            'DI_EFFECT_YOUTRACK_URL',
            'DI_EFFECT_YOUTRACK_TOKEN',
            'DI_EFFECT_YOUTRACK_PROJECT',
        ),
        'control_plane': (),
    }
    return mapping.get(provider, ())


def _fake_status(provider, *, allow_adapter_mode, enforce_single_master, environ):
    _ = enforce_single_master
    _ = environ
    if provider == 'control_plane':
        return {
            'authoritative_provider': True,
            'control_plane_locked': True,
            'adapter_only': False,
            'allowed_in_current_mode': True,
            'violations': [],
        }
    if provider in ('youtrack', 'gitlab'):
        if allow_adapter_mode:
            return {
                'authoritative_provider': False,
                'control_plane_locked': False,
                'adapter_only': True,
                'allowed_in_current_mode': True,
                'violations': [],
            }
        return {
            'authoritative_provider': False,
            'control_plane_locked': False,
            'adapter_only': True,
            'allowed_in_current_mode': False,
            'violations': [
                'provider={0} is adapter-only; enable adapter mode explicitly'.format(provider)
            ],
        }
    message = 'unexpected provider: {0}'.format(provider)
    raise AssertionError(message)


def _configure_contract_defaults(monkeypatch):
    monkeypatch.setattr(
        module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('control_plane', 'youtrack', 'gitlab')
    )
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('youtrack', 'gitlab'))
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_PROVIDER', 'control_plane')
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_MCP_PROFILE', 'agentic-memory')
    monkeypatch.setattr(
        module,
        'WORK_TRACKING_MCP_PROFILE_BY_PROVIDER',
        {
            'control_plane': 'agentic-memory',
            'youtrack': 'agentic-team',
            'gitlab': 'agentic-team-gitlab',
        },
    )
    monkeypatch.setattr(module, 'single_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(module, 'required_env_for_provider', _required_env)
    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_status)


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_when_contract_is_consistent(tmp_path, monkeypatch):
    _configure_contract_defaults(monkeypatch)
    env_path = tmp_path / '.env.tools.example'
    env_path.write_text(
        '\n'.join(
            (
                'DI_EFFECT_GITLAB_URL=https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN=token',
                'DI_EFFECT_GITLAB_PROJECT_ID=1',
                'DI_EFFECT_GITLAB_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_URL=https://youtrack.example.com',
                'DI_EFFECT_YOUTRACK_TOKEN=token',
                'DI_EFFECT_YOUTRACK_PROJECT=PRJ',
                'DI_EFFECT_YOUTRACK_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'ENV_TOOLS_EXAMPLE_REL', Path('.env.tools.example'))
    monkeypatch.setattr(
        module,
        'load_mcp_assembly',
        lambda root: _FakeAssembly(
            {
                'agentic-memory': 'none',
                'agentic-team-gitlab': 'gitlab',
                'agentic-team': 'youtrack',
            }
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_missing_env_key(tmp_path, monkeypatch):
    _configure_contract_defaults(monkeypatch)
    env_path = tmp_path / '.env.tools.example'
    env_path.write_text(
        '\n'.join(
            (
                'DI_EFFECT_GITLAB_URL=https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN=token',
                'DI_EFFECT_GITLAB_PROJECT_ID=1',
                'DI_EFFECT_GITLAB_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_URL=https://youtrack.example.com',
                'DI_EFFECT_YOUTRACK_TOKEN=token',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'ENV_TOOLS_EXAMPLE_REL', Path('.env.tools.example'))
    monkeypatch.setattr(
        module,
        'load_mcp_assembly',
        lambda root: _FakeAssembly(
            {
                'agentic-memory': 'none',
                'agentic-team-gitlab': 'gitlab',
                'agentic-team': 'youtrack',
            }
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('DI_EFFECT_YOUTRACK_PROJECT' in issue for issue in issues)


def test_validate_policy_contract_rejects_orchestration_provider_tokens():
    issues = []
    module._validate_policy_contract(  # noqa: SLF001
        allowed=('control_plane', 'youtrack', 'gitlab', 'taskmaster'),
        adapter_only=('youtrack', 'gitlab'),
        master='control_plane',
        expected_adapters=('youtrack', 'gitlab'),
        default_provider='control_plane',
        issues=issues,
    )
    assert any('orchestration-only token' in issue for issue in issues)


def test_validate_policy_contract_requires_only_primary_trackers():
    issues = []
    module._validate_policy_contract(  # noqa: SLF001
        allowed=('control_plane', 'gitlab', 'youtrack'),
        adapter_only=('gitlab', 'youtrack'),
        master='control_plane',
        expected_adapters=('gitlab', 'youtrack'),
        default_provider='control_plane',
        issues=issues,
    )
    assert not any('required provider missing from policy' in issue for issue in issues)


def test_collect_issues_reports_mcp_profile_provider_mismatch(tmp_path, monkeypatch):
    _configure_contract_defaults(monkeypatch)
    env_path = tmp_path / '.env.tools.example'
    env_path.write_text(
        '\n'.join(
            (
                'DI_EFFECT_GITLAB_URL=https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN=token',
                'DI_EFFECT_GITLAB_PROJECT_ID=1',
                'DI_EFFECT_GITLAB_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_URL=https://youtrack.example.com',
                'DI_EFFECT_YOUTRACK_TOKEN=token',
                'DI_EFFECT_YOUTRACK_PROJECT=PRJ',
                'DI_EFFECT_YOUTRACK_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'ENV_TOOLS_EXAMPLE_REL', Path('.env.tools.example'))
    monkeypatch.setattr(
        module,
        'load_mcp_assembly',
        lambda root: _FakeAssembly(
            {
                'agentic-memory': 'none',
                'agentic-team-gitlab': 'gitlab',
                'agentic-team': 'gitlab',
            }
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('contract profile provider mismatch' in issue for issue in issues)


def test_collect_issues_reports_default_mcp_profile_mapping_drift(tmp_path, monkeypatch):
    _configure_contract_defaults(monkeypatch)
    env_path = tmp_path / '.env.tools.example'
    env_path.write_text(
        '\n'.join(
            (
                'DI_EFFECT_GITLAB_URL=https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN=token',
                'DI_EFFECT_GITLAB_PROJECT_ID=1',
                'DI_EFFECT_GITLAB_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_URL=https://youtrack.example.com',
                'DI_EFFECT_YOUTRACK_TOKEN=token',
                'DI_EFFECT_YOUTRACK_PROJECT=PRJ',
                'DI_EFFECT_YOUTRACK_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'ENV_TOOLS_EXAMPLE_REL', Path('.env.tools.example'))
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_MCP_PROFILE', 'agentic-team')
    monkeypatch.setattr(
        module,
        'load_mcp_assembly',
        lambda root: _FakeAssembly(
            {
                'agentic-memory': 'none',
                'agentic-team-gitlab': 'gitlab',
                'agentic-team': 'youtrack',
            }
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any(
        'default work-tracking MCP profile must match default provider mapping' in issue
        for issue in issues
    )


def test_collect_issues_reports_missing_mapped_contract_profile(tmp_path, monkeypatch):
    _configure_contract_defaults(monkeypatch)
    env_path = tmp_path / '.env.tools.example'
    env_path.write_text(
        '\n'.join(
            (
                'DI_EFFECT_GITLAB_URL=https://gitlab.example.com',
                'DI_EFFECT_GITLAB_TOKEN=token',
                'DI_EFFECT_GITLAB_PROJECT_ID=1',
                'DI_EFFECT_GITLAB_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_URL=https://youtrack.example.com',
                'DI_EFFECT_YOUTRACK_TOKEN=token',
                'DI_EFFECT_YOUTRACK_PROJECT=PRJ',
                'DI_EFFECT_YOUTRACK_TIMEOUT_SECONDS=20',
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'ENV_TOOLS_EXAMPLE_REL', Path('.env.tools.example'))
    monkeypatch.setattr(
        module,
        'WORK_TRACKING_MCP_PROFILE_BY_PROVIDER',
        {
            'control_plane': 'agentic-memory',
            'youtrack': 'missing-profile',
            'gitlab': 'agentic-team-gitlab',
        },
    )
    monkeypatch.setattr(
        module,
        'load_mcp_assembly',
        lambda root: _FakeAssembly(
            {
                'agentic-memory': 'none',
                'agentic-team-gitlab': 'gitlab',
                'agentic-team': 'youtrack',
            }
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any(
        'mapped work-tracking MCP profile missing from contract profiles' in issue
        for issue in issues
    )


def test_main_emits_failure_report(monkeypatch, tmp_path: Path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('control_plane', 'gitlab', 'youtrack')
    )
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('gitlab', 'youtrack'))
    monkeypatch.setattr(module, 'single_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda root: [
            'env tools example missing required key for provider youtrack: DI_EFFECT_YOUTRACK_PROJECT'
        ],
    )

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Work-Tracking Provider Contract' in output
    assert 'Summary' in output
    assert 'Master provider' in output
    assert 'Allowed providers' in output
    assert 'Issues' in output
    assert 'Hint' in output
    assert 'DI_EFFECT_YOUTRACK_PROJECT' in output


def test_main_emits_success_when_provider_contract_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('control_plane', 'gitlab', 'youtrack')
    )
    monkeypatch.setattr(module, 'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS', ('gitlab', 'youtrack'))
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_MCP_PROFILE', 'agentic-memory')
    monkeypatch.setattr(
        module,
        'WORK_TRACKING_MCP_PROFILE_BY_PROVIDER',
        {
            'control_plane': 'agentic-memory',
            'youtrack': 'agentic-team',
            'gitlab': 'agentic-team-gitlab',
        },
    )
    monkeypatch.setattr(module, 'single_master_provider', lambda: 'control_plane')
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Work-tracking provider contract passed.']
