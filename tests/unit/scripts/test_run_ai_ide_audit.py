"""Tests for scripts.run.run_ai_ide_audit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace

from scripts.run import run_ai_ide_audit

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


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
    run_dir = root / '.config' / 'ide' / 'pycharm' / 'runConfigurations'
    for name in (
        'run_ai_ide_audit.xml',
        'run_ai_ide_audit_with_mcp.xml',
        'run_ide_check.xml',
        'run_mcp_ai_install.xml',
        'run_mcp_ai_smoke.xml',
        'run_mcp_doctor.xml',
        'run_mcp_junie_install.xml',
        'run_mcp_junie_smoke.xml',
    ):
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


def test_run_mcp_checks_executes_doctor_and_smoke(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run(command, cwd=None, capture_output=False):  # noqa: ANN001
        commands.append((list(command), cwd, capture_output))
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
            ['/usr/bin/python', '-m', 'di_effect_tooling.mcp', 'doctor'],
            tmp_path,
            True,
        ),
        (
            ['/usr/bin/python', '-m', 'di_effect_tooling.mcp', 'smoke', '--use-ai-config'],
            tmp_path,
            True,
        ),
        (
            ['/usr/bin/python', '-m', 'di_effect_tooling.mcp', 'smoke', '--use-junie-config'],
            tmp_path,
            True,
        ),
    ]


def test_run_includes_mcp_checks_when_enabled(monkeypatch, tmp_path: Path):
    emitted = []
    captured = {}
    sentinel_checks = [run_ai_ide_audit.AuditCheck('MCP doctor', True, 'passed')]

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
        run_ai_ide_audit, 'emit_line', lambda *parts, **_kwargs: emitted.append(parts[0])
    )

    code = run_ai_ide_audit._run(  # noqa: SLF001
        SimpleNamespace(
            ide_dir='.idea',
            template_dir='.config/ide/pycharm',
            manual=False,
            with_mcp=True,
            python_cmd='/usr/bin/python',
        )
    )

    assert code == 0
    assert captured == {'root': tmp_path, 'python_cmd': '/usr/bin/python'}
    assert 'AI IDE baseline checks passed.' in emitted
    assert '[ok] MCP doctor: passed' in emitted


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
