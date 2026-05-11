"""Tests for scripts.run.run_ai_ide_audit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace

from scripts.run import run_ai_ide_audit

WORK_TRACKING_PROVIDER = run_ai_ide_audit._WORK_TRACKING_PROVIDER
WORK_TRACKING_PROFILE = run_ai_ide_audit._WORK_TRACKING_PROFILE
WORK_TRACKING_PROVIDER_LABEL = run_ai_ide_audit._WORK_TRACKING_PROVIDER_LABEL
PROFILE_REQUIRED_MCP_SERVERS = run_ai_ide_audit._PROFILE_REQUIRED_MCP_SERVERS
PROFILE_REQUIRED_MCP_LABEL = run_ai_ide_audit._PROFILE_REQUIRED_MCP_LABEL

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _render_mcp_config(*server_names: str) -> str:
    entries = ',\n'.join(
        f'''    "{name}": {{
      "command": "npx"
    }}'''
        for name in server_names
    )
    return '{\n  "mcpServers": {\n' + entries + '\n  }\n}\n'


def _render_enabled_mcp_commands(*server_names: str) -> str:
    entries = '\n'.join(
        f'''      <McpServerConfigurationProperties>
        <option name="enabled" value="true" />
        <option name="name" value="{name}" />
      </McpServerConfigurationProperties>'''
        for name in server_names
    )
    return f"""<application>
  <component name="McpApplicationServerCommands" autoEnableExternalChanges="true">
    <commands>
{entries}
      <McpServerConfigurationProperties>
        <option name="enabled" value="false" />
        <option name="name" value="memory" />
      </McpServerConfigurationProperties>
    </commands>
  </component>
</application>
"""


def _create_recommended_layout(root: Path) -> None:
    _write(
        root / '.aiignore',
        """# Local AI state
.idea/
var/
.ai/mcp/mcp.json
""",
    )
    _write(
        root / '.aiassistant' / 'rules' / 'repo-baseline.md',
        """---
apply: always
---

Read AGENTS.md first.
""",
    )
    _write(
        root / '.aiassistant' / 'rules' / 'self-review.md',
        """---
apply: always
---

Report findings first.
""",
    )
    _write(
        root / '.aiassistant' / 'rules' / 'README.md',
        """# AI Assistant Project Rules

- python-implementation.md
- docs-governance.md
- openspec-workflow.md
- mcp-tooling.md
""",
    )
    _write(root / '.aiassistant' / 'rules' / 'python-implementation.md', '# Python\n')
    _write(root / '.aiassistant' / 'rules' / 'docs-governance.md', '# Docs\n')
    _write(root / '.aiassistant' / 'rules' / 'openspec-workflow.md', '# OpenSpec\n')
    _write(root / '.aiassistant' / 'rules' / 'mcp-tooling.md', '# MCP\n')
    _write(
        root / '.ai' / 'mcp' / 'mcp.json',
        _render_mcp_config('di-effect-ssot', *PROFILE_REQUIRED_MCP_SERVERS),
    )
    _write(
        root / '.config' / 'ide' / 'pycharm' / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "guidelinesPath": "AGENTS.md"
}]]></component>
</project>
""",
    )
    _write(
        root / '.idea' / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "questionFrequencyLevel": "AskWhenNeeded",
  "guidelinesPath": "AGENTS.md"
}]]></component>
</project>
""",
    )
    technologies = """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.python" />
      </set>
    </option>
  </component>
</project>
"""
    _write(root / '.config' / 'ide' / 'pycharm' / 'JunieProjectTechnologies.xml', technologies)
    _write(root / '.idea' / 'JunieProjectTechnologies.xml', technologies)
    run_config_names = (
        'run_ai_ide_audit.xml',
        'run_ai_ide_audit_with_mcp.xml',
        'run_ide_apply.xml',
        'run_ide_check.xml',
        'run_mcp_ai_install.xml',
        'run_mcp_ai_smoke.xml',
        'run_mcp_doctor.xml',
        'run_mcp_junie_install.xml',
        'run_mcp_junie_smoke.xml',
    )
    for run_dir in (
        root / '.config' / 'ide' / 'pycharm' / 'runConfigurations',
        root / '.idea' / 'runConfigurations',
    ):
        for name in run_config_names:
            if name == 'run_mcp_ai_install.xml':
                _write(
                    run_dir / name,
                    f"""<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli install --clients ai --profile {WORK_TRACKING_PROFILE} --skip-pycharm" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="install --clients ai --profile {WORK_TRACKING_PROFILE} --skip-pycharm" />
  </configuration>
</component>
""",
                )
                continue
            if name == 'run_mcp_ai_smoke.xml':
                _write(
                    run_dir / name,
                    """<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_smoke --use-ai-config" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_smoke" />
    <option name="PARAMETERS" value="--use-ai-config" />
  </configuration>
</component>
""",
                )
                continue
            if name == 'run_mcp_junie_install.xml':
                _write(
                    run_dir / name,
                    f"""<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli install --clients junie --profile {WORK_TRACKING_PROFILE} --skip-pycharm" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="install --clients junie --profile {WORK_TRACKING_PROFILE} --skip-pycharm" />
  </configuration>
</component>
""",
                )
                continue
            if name == 'run_mcp_junie_smoke.xml':
                _write(
                    run_dir / name,
                    """<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_smoke --use-junie-config" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_smoke" />
    <option name="PARAMETERS" value="--use-junie-config" />
  </configuration>
</component>
""",
                )
                continue
            if name == 'run_mcp_doctor.xml':
                _write(
                    run_dir / name,
                    """<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli doctor" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="doctor" />
  </configuration>
</component>
""",
                )
                continue
            _write(run_dir / name, '<component name="ProjectRunConfigurationManager" />\n')


# ============================================================================
# Tests
# ============================================================================


def test_collect_auto_checks_accepts_recommended_layout(tmp_path: Path):
    _create_recommended_layout(tmp_path)

    checks = run_ai_ide_audit._collect_auto_checks(  # noqa: SLF001
        tmp_path,
        tmp_path / '.idea',
        tmp_path / '.config' / 'ide' / 'pycharm',
    )

    assert checks
    assert all(check.ok for check in checks)


def test_collect_auto_checks_reports_junie_and_aiignore_drift(tmp_path: Path):
    _create_recommended_layout(tmp_path)
    _write(
        tmp_path / '.aiignore',
        """# Local AI state
.idea/
var/
""",
    )
    _write(
        tmp_path / '.config' / 'ide' / 'pycharm' / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "questionFrequencyLevel": "NeverAsk",
  "guidelinesPath": "AGENTS.md"
}]]></component>
</project>
""",
    )
    (tmp_path / '.aiassistant' / 'rules' / 'mcp-tooling.md').unlink()
    _write(
        tmp_path / '.idea' / 'junie.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProject"><![CDATA[{
  "guidelinesPath": "rules\\\\guidelines.md"
}]]></component>
</project>
""",
    )
    _write(
        tmp_path / '.idea' / 'JunieProjectTechnologies.xml',
        """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="JunieProjectTechnologies">
    <option name="explicitlyEnabledTechs">
      <set>
        <option value="junie.js" />
      </set>
    </option>
  </component>
</project>
""",
    )
    (
        tmp_path / '.config' / 'ide' / 'pycharm' / 'runConfigurations' / 'run_mcp_ai_smoke.xml'
    ).unlink()

    checks = run_ai_ide_audit._collect_auto_checks(  # noqa: SLF001
        tmp_path,
        tmp_path / '.idea',
        tmp_path / '.config' / 'ide' / 'pycharm',
    )
    by_name = {check.name: check for check in checks}

    assert by_name['AI ignore baseline'].ok is False
    assert '.ai/mcp/mcp.json' in by_name['AI ignore baseline'].detail
    assert by_name['Scoped AI Assistant rule pack'].ok is False
    assert 'mcp-tooling.md' in by_name['Scoped AI Assistant rule pack'].detail
    assert by_name['Tracked Junie guidance baseline'].ok is False
    assert (
        'should not lock local Junie preferences'
        in by_name['Tracked Junie guidance baseline'].detail
    )
    assert by_name['Local Junie guidance baseline'].ok is False
    assert 'guidelinesPath drifted' in by_name['Local Junie guidance baseline'].detail
    assert by_name['Local Junie technologies baseline'].ok is False
    assert by_name['Shared AI/MCP run configurations'].ok is False
    assert 'run_mcp_ai_smoke.xml' in by_name['Shared AI/MCP run configurations'].detail
    assert by_name['Local AI/MCP run configurations'].ok is True


def test_collect_auto_checks_reports_local_run_config_drift(tmp_path: Path):
    _create_recommended_layout(tmp_path)
    (tmp_path / '.idea' / 'runConfigurations' / 'run_ide_apply.xml').unlink()

    checks = run_ai_ide_audit._collect_auto_checks(  # noqa: SLF001
        tmp_path,
        tmp_path / '.idea',
        tmp_path / '.config' / 'ide' / 'pycharm',
    )
    by_name = {check.name: check for check in checks}

    assert by_name['Shared AI/MCP run configurations'].ok is True
    assert by_name['Local AI/MCP run configurations'].ok is False
    assert 'run_ide_apply.xml' in by_name['Local AI/MCP run configurations'].detail


def test_collect_auto_checks_reports_mcp_install_profile_drift(tmp_path: Path):
    _create_recommended_layout(tmp_path)
    _write(
        tmp_path / '.config' / 'ide' / 'pycharm' / 'runConfigurations' / 'run_mcp_ai_install.xml',
        """<component name="ProjectRunConfigurationManager">
  <configuration name="python -m scripts.run.run_mcp_cli install --clients ai --profile stale-profile --skip-pycharm" type="PythonConfigurationType" factoryName="Python">
    <option name="SCRIPT_NAME" value="scripts.run.run_mcp_cli" />
    <option name="PARAMETERS" value="install --clients ai --profile stale-profile --skip-pycharm" />
  </configuration>
</component>
""",
    )

    checks = run_ai_ide_audit._collect_auto_checks(  # noqa: SLF001
        tmp_path,
        tmp_path / '.idea',
        tmp_path / '.config' / 'ide' / 'pycharm',
    )
    by_name = {check.name: check for check in checks}

    assert by_name['Shared AI/MCP run configurations'].ok is False
    assert 'run_mcp_ai_install.xml' in by_name['Shared AI/MCP run configurations'].detail
    assert WORK_TRACKING_PROFILE in by_name['Shared AI/MCP run configurations'].detail
    assert by_name['Local AI/MCP run configurations'].ok is True


def test_collect_local_user_advisories_reads_detected_settings(monkeypatch, tmp_path: Path):
    _create_recommended_layout(tmp_path)
    ai_home_config = tmp_path / '.home' / 'ai' / 'mcp.json'
    junie_home_config = tmp_path / '.home' / 'junie' / 'mcp.json'
    user_root = tmp_path / 'PyCharm2025.3'
    options_dir = user_root / 'options'
    _write(
        ai_home_config,
        _render_mcp_config('desktop-commander', *PROFILE_REQUIRED_MCP_SERVERS),
    )
    _write(
        junie_home_config,
        """{
  "mcpServers": {
    "desktop-commander": {
      "command": "python"
    }
  }
}
""",
    )
    _write(
        options_dir / 'junie.xml',
        """<application>
  <component name="JunieProject">
    <option name="model" value="Neutral Model 4.6" />
  </component>
</application>
""",
    )
    _write(
        options_dir / 'llm.mcpServers.xml',
        _render_enabled_mcp_commands('desktop-commander', *PROFILE_REQUIRED_MCP_SERVERS),
    )
    _write(
        options_dir / 'mcpServer.xml',
        """<application>
  <component name="McpServerSettings">
    <option name="enableMcpServer" value="true" />
    <option name="enableBraveMode" value="false" />
  </component>
</application>
""",
    )
    _write(
        options_dir / 'AIAssistantPromptLibraryStorage.xml',
        """<application>
  <component name="AIAssistantPromptLibraryStorage">
    <option name="prompts">
      <map>
        <entry key="custom_prompt">
          <value>
            <AIAssistantStoredPrompt>
              <option name="builtIn" value="false" />
            </AIAssistantStoredPrompt>
          </value>
        </entry>
        <entry key="builtin_prompt">
          <value>
            <AIAssistantStoredPrompt>
              <option name="builtIn" value="true" />
            </AIAssistantStoredPrompt>
          </value>
        </entry>
      </map>
    </option>
  </component>
</application>
""",
    )
    monkeypatch.setattr(
        run_ai_ide_audit, 'resolve_pycharm_root', lambda override=None: str(user_root)
    )
    monkeypatch.setattr(run_ai_ide_audit, 'default_ai_path', lambda: str(ai_home_config))
    monkeypatch.setattr(run_ai_ide_audit, 'default_junie_path', lambda: str(junie_home_config))

    advisories = run_ai_ide_audit._collect_local_user_advisories(  # noqa: SLF001
        tmp_path / '.idea',
        pycharm_config_root=None,
    )
    by_name = {item.name: item.detail for item in advisories}

    assert by_name['Junie project question frequency'] == 'AskWhenNeeded'
    assert by_name['Repo-local project MCP'] == f'{PROFILE_REQUIRED_MCP_LABEL} enabled (2 server(s))'
    expected_home_count = 1 + len(PROFILE_REQUIRED_MCP_SERVERS)
    assert (
        by_name['AI Assistant home MCP config']
        == f'{PROFILE_REQUIRED_MCP_LABEL} enabled ({expected_home_count} server(s))'
    )
    assert by_name['Junie home MCP config'] == f'missing {", ".join(PROFILE_REQUIRED_MCP_SERVERS)} (1 server(s))'
    assert by_name['PyCharm user config root'] == str(user_root)
    assert by_name['Junie user model'] == 'Neutral Model 4.6'
    assert by_name['AI Assistant MCP auto-enable'] == 'enabled'
    enabled_preview = ', '.join(
        sorted(('desktop-commander', *PROFILE_REQUIRED_MCP_SERVERS))
    )
    assert by_name['PyCharm enabled MCP commands'] == (
        f'{PROFILE_REQUIRED_MCP_LABEL} enabled '
        f'({1 + len(PROFILE_REQUIRED_MCP_SERVERS)} enabled: {enabled_preview})'
    )
    assert by_name['PyCharm MCP server'] == 'server enabled, Brave mode disabled'
    assert by_name['AI Assistant custom prompts'] == '1 custom prompt(s)'


def test_collect_local_user_advisories_handles_missing_user_root(monkeypatch, tmp_path: Path):
    _create_recommended_layout(tmp_path)
    ai_home_config = tmp_path / '.home' / 'ai' / 'mcp.json'
    junie_home_config = tmp_path / '.home' / 'junie' / 'mcp.json'
    _write(
        ai_home_config,
        _render_mcp_config(*PROFILE_REQUIRED_MCP_SERVERS),
    )
    _write(
        junie_home_config,
        """{
  "mcpServers": {
    "desktop-commander": {
      "command": "python"
    }
  }
}
""",
    )

    def _raise_value_error(override=None):  # noqa: ANN001
        raise ValueError('no installed PyCharm config directory')

    monkeypatch.setattr(run_ai_ide_audit, 'resolve_pycharm_root', _raise_value_error)
    monkeypatch.setattr(run_ai_ide_audit, 'default_ai_path', lambda: str(ai_home_config))
    monkeypatch.setattr(run_ai_ide_audit, 'default_junie_path', lambda: str(junie_home_config))

    advisories = run_ai_ide_audit._collect_local_user_advisories(  # noqa: SLF001
        tmp_path / '.idea',
        pycharm_config_root=None,
    )
    by_name = {item.name: item.detail for item in advisories}

    assert by_name['Junie project question frequency'] == 'AskWhenNeeded'
    assert by_name['Repo-local project MCP'] == f'{PROFILE_REQUIRED_MCP_LABEL} enabled (2 server(s))'
    assert (
        by_name['AI Assistant home MCP config']
        == f'{PROFILE_REQUIRED_MCP_LABEL} enabled ({len(PROFILE_REQUIRED_MCP_SERVERS)} server(s))'
    )
    assert by_name['Junie home MCP config'] == f'missing {", ".join(PROFILE_REQUIRED_MCP_SERVERS)} (1 server(s))'
    assert (
        'unavailable: no installed PyCharm config directory' in by_name['PyCharm user config root']
    )


def test_collect_local_user_advisories_reports_disabled_repo_local_project_mcp(
    monkeypatch, tmp_path: Path
):
    _create_recommended_layout(tmp_path)
    repo_local_mcp = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    ai_home_config = tmp_path / '.home' / 'ai' / 'mcp.json'
    junie_home_config = tmp_path / '.home' / 'junie' / 'mcp.json'
    _write(repo_local_mcp, '{\n  "mcpServers": {}\n}\n')
    _write(
        ai_home_config,
        _render_mcp_config(*PROFILE_REQUIRED_MCP_SERVERS),
    )
    _write(
        junie_home_config,
        _render_mcp_config(*PROFILE_REQUIRED_MCP_SERVERS),
    )
    monkeypatch.setattr(
        run_ai_ide_audit, 'resolve_pycharm_root', lambda override=None: str(tmp_path / '.user')
    )
    monkeypatch.setattr(run_ai_ide_audit, 'default_ai_path', lambda: str(ai_home_config))
    monkeypatch.setattr(run_ai_ide_audit, 'default_junie_path', lambda: str(junie_home_config))

    advisories = run_ai_ide_audit._collect_local_user_advisories(  # noqa: SLF001
        tmp_path / '.idea',
        pycharm_config_root=None,
    )
    by_name = {item.name: item.detail for item in advisories}

    assert by_name['Repo-local project MCP'] == 'disabled (0 server(s))'


def test_run_mcp_checks_executes_doctor_and_smoke(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run(command, cwd=None, env=None, capture_output=False):  # noqa: ANN001
        commands.append((list(command), cwd, capture_output, env))
        return CompletedProcess(command, 0, stdout='ok', stderr='')

    monkeypatch.setattr(run_ai_ide_audit, 'run_command', _fake_run)

    checks = run_ai_ide_audit._run_mcp_checks(tmp_path, python_cmd='/usr/bin/python')  # noqa: SLF001

    assert [check.name for check in checks] == [
        'MCP doctor',
        'AI Assistant home MCP smoke',
        'Junie home MCP smoke',
    ]
    assert all(check.ok for check in checks)
    assert commands == [
        (
            [
                '/usr/bin/python',
                '-m',
                'di_effect_tooling.mcp',
                'doctor',
                '--profile',
                WORK_TRACKING_PROFILE,
            ],
            tmp_path,
            True,
            commands[0][3],
        ),
        (
            ['/usr/bin/python', '-m', 'di_effect_tooling.mcp', 'smoke', '--use-ai-config'],
            tmp_path,
            True,
            commands[1][3],
        ),
        (
            ['/usr/bin/python', '-m', 'di_effect_tooling.mcp', 'smoke', '--use-junie-config'],
            tmp_path,
            True,
            commands[2][3],
        ),
    ]
    assert all(call[3] is not None for call in commands)
    assert all('PYTHONPATH' in call[3] for call in commands)
    assert all(str(tmp_path) in call[3]['PYTHONPATH'] for call in commands)


def test_run_mcp_checks_surfaces_last_failure_line(monkeypatch, tmp_path: Path):
    def _fake_run(command, cwd=None, env=None, capture_output=False):  # noqa: ANN001
        return CompletedProcess(
            command,
            1,
            stdout='',
            stderr=(
                'Traceback (most recent call last):\n'
                "ModuleNotFoundError: No module named 'di_effect_tooling.mcp.runtime.catalog'\n"
            ),
        )

    monkeypatch.setattr(run_ai_ide_audit, 'run_command', _fake_run)

    checks = run_ai_ide_audit._run_mcp_checks(tmp_path, python_cmd='/usr/bin/python')  # noqa: SLF001

    assert [check.detail for check in checks] == [
        "failed: ModuleNotFoundError: No module named 'di_effect_tooling.mcp.runtime.catalog'",
        "failed: ModuleNotFoundError: No module named 'di_effect_tooling.mcp.runtime.catalog'",
        "failed: ModuleNotFoundError: No module named 'di_effect_tooling.mcp.runtime.catalog'",
    ]


def test_summarize_process_output_prefers_failed_json_payload():
    stdout = """[
  {
    "name": "filesystem",
    "ok": true
  },
  {
    "name": "youtrack",
    "ok": false,
    "error": "auth endpoint timed out"
  },
  {
    "name": "memory",
    "ok": false,
    "error": "tool call failed"
  }
]"""

    assert (
        run_ai_ide_audit._summarize_process_output(stdout, '', failed=True)  # noqa: SLF001
        == 'youtrack: auth endpoint timed out; memory: tool call failed'
    )


def test_run_includes_mcp_checks_when_enabled(monkeypatch, tmp_path: Path):
    emitted = []
    captured = {}
    sentinel_checks = [run_ai_ide_audit.AuditCheck('MCP doctor', True, 'passed')]
    sentinel_advisories = [
        run_ai_ide_audit.AdvisoryItem('Junie user model', 'default recommended model')
    ]

    monkeypatch.setattr(run_ai_ide_audit, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_ai_ide_audit,
        '_collect_auto_checks',
        lambda root, idea_dir, template_dir: [  # noqa: ANN001
            run_ai_ide_audit.AuditCheck('AI ignore baseline', True, 'ok')
        ],
    )
    monkeypatch.setattr(
        run_ai_ide_audit,
        '_run_mcp_checks',
        lambda root, python_cmd: (
            captured.update({'root': root, 'python_cmd': python_cmd}) or sentinel_checks
        ),  # noqa: ANN001
    )
    monkeypatch.setattr(
        run_ai_ide_audit,
        '_collect_local_user_advisories',
        lambda idea_dir, pycharm_config_root: sentinel_advisories,  # noqa: ANN001
    )
    monkeypatch.setattr(
        run_ai_ide_audit, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0])
    )

    code = run_ai_ide_audit._run(  # noqa: SLF001
        SimpleNamespace(
            ide_dir='.idea',
            template_dir='.config/ide/pycharm',
            manual=False,
            with_mcp=True,
            pycharm_config_root=None,
            python_cmd='/usr/bin/python',
        )
    )

    assert code == 0
    assert captured == {'root': tmp_path, 'python_cmd': '/usr/bin/python'}
    assert 'AI IDE baseline checks passed.' in emitted
    assert '[ok] MCP doctor: passed' in emitted
    assert 'Detected local PyCharm AI settings:' in emitted
    assert '- Junie user model: default recommended model' in emitted


def test_emit_report_prints_manual_checklist(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        run_ai_ide_audit, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0])
    )

    code = run_ai_ide_audit._emit_report(  # noqa: SLF001
        [
            run_ai_ide_audit.AuditCheck('AI ignore baseline', True, 'ok'),
            run_ai_ide_audit.AuditCheck('Local Junie guidance baseline', False, 'drift'),
        ],
        manual=True,
    )

    assert code == 1
    assert emitted[0] == 'AI IDE baseline checks failed.'
    assert 'Auto-checked items:' in emitted
    assert 'Manual PyCharm settings to confirm:' in emitted
    assert 'Reference: docs/guides/reference/ide-tooling.md' in emitted


def test_emit_report_prints_local_user_advisories(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        run_ai_ide_audit, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0])
    )

    code = run_ai_ide_audit._emit_report(  # noqa: SLF001
        [run_ai_ide_audit.AuditCheck('AI ignore baseline', True, 'ok')],
        manual=False,
        advisories=[
            run_ai_ide_audit.AdvisoryItem('Junie user model', 'Neutral Model 4.6'),
            run_ai_ide_audit.AdvisoryItem(
                'PyCharm MCP server', 'server enabled, Brave mode enabled'
            ),
        ],
    )

    assert code == 0
    assert 'Detected local PyCharm AI settings:' in emitted
    assert '- Junie user model: Neutral Model 4.6' in emitted
    assert '- PyCharm MCP server: server enabled, Brave mode enabled' in emitted


def test_emit_report_prints_mcp_refresh_commands(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        run_ai_ide_audit, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0])
    )

    code = run_ai_ide_audit._emit_report(  # noqa: SLF001
        [
            run_ai_ide_audit.AuditCheck(
                'MCP doctor',
                False,
                'failed: repo local ai config needs refresh: add desktop-commander',
            ),
            run_ai_ide_audit.AuditCheck(
                'AI Assistant home MCP smoke',
                True,
                'passed',
            ),
        ],
        manual=False,
    )

    assert code == 1
    assert 'Suggested MCP refresh commands:' in emitted
    assert (
        f'- just mcp-ai-install profile={WORK_TRACKING_PROFILE}'
        in emitted
    )
    assert (
        f'- python -m scripts.sync.sync_local_mcp_config --profile {WORK_TRACKING_PROFILE}'
        in emitted
    )
    assert f'- just _mcp args="doctor --profile {WORK_TRACKING_PROFILE} --json"' in emitted
    assert (
        f'- python -m scripts.run.run_work_tracking_provider --provider {WORK_TRACKING_PROVIDER} '
        '--require-runtime --json-output' in emitted
    )
