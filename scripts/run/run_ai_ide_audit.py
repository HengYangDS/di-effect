"""Audit local PyCharm AI Assistant and Junie baseline settings."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_DEFAULTS = SimpleNamespace(
    ide_dir='.idea',
    template_dir='.config/ide/pycharm',
    manual=True,
    with_mcp=False,
    python_cmd=sys.executable,
)

_REQUIRED_AIIGNORE_PATTERNS = (
    '.idea/',
    'var/',
    '.ai/mcp/mcp.json',
)
_REQUIRED_SCOPED_RULE_FILES = (
    'README.md',
    'python-implementation.md',
    'docs-governance.md',
    'openspec-workflow.md',
    'mcp-tooling.md',
)
_REQUIRED_TEMPLATE_RUN_CONFIGS = (
    'run_ai_ide_audit.xml',
    'run_ai_ide_audit_with_mcp.xml',
    'run_ide_check.xml',
    'run_mcp_ai_install.xml',
    'run_mcp_ai_smoke.xml',
    'run_mcp_doctor.xml',
    'run_mcp_junie_install.xml',
    'run_mcp_junie_smoke.xml',
)
_MANUAL_CHECKS = (
    'AI Assistant: enable Project rules and attach .aiassistant/rules/repo-baseline.md as Always.',
    'AI Assistant: set Path to rules for AI Self-Review = .aiassistant/rules/self-review.md.',
    'AI Assistant: attach .aiassistant/rules/python-implementation.md by file patterns = packages/**, scripts/**, tests/**, conftest.py, sitecustomize.py.',
    'AI Assistant: attach .aiassistant/rules/docs-governance.md by file patterns = docs/**, rules/**.',
    'AI Assistant: attach .aiassistant/rules/openspec-workflow.md by file patterns = openspec/**.',
    'AI Assistant: attach .aiassistant/rules/mcp-tooling.md by file patterns = .config/tooling/mcp/**, tools/mcp/**, .ai/mcp/**, packages/di-effect-tooling/src/di_effect_tooling/mcp/**.',
    'AI Assistant: enable usage restrictions from .aiignore and keep Codebase mode on for repo-wide work.',
    'AI Assistant MCP: keep repo MCP servers at Project level and auto-enable new/changed servers.',
    'Junie: prefer AI Chat entrypoint, keep guidelines path at AGENTS.md, and keep Python enabled.',
    'Junie: use Ask for analysis, Code for implementation, and keep the default question rate unless low interruption matters more.',
    'Junie: prefer Action Allowlist before Brave mode and enable semantic indexing for large-repo work.',
    'Models: keep JetBrains AI active for full feature coverage; if using an OpenAI-compatible provider, enable tool calling.',
    'Completion: use cloud completion for primary repo file types, keep completion mode Focused, and tune Next edit suggestions locally.',
    'Prompting: use Prompt Library for recurring repo tasks instead of duplicating long prompts in chat history.',
)


class AuditCheck(NamedTuple):
    """One audit result."""

    name: str
    ok: bool
    detail: str


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Audit local PyCharm AI Assistant and Junie settings.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    ide_dir: str = typer.Option(
        _DEFAULTS.ide_dir,
        '--ide-dir',
        help='Local IDE settings directory.',
    ),
    template_dir: str = typer.Option(
        _DEFAULTS.template_dir,
        '--template-dir',
        help='Tracked PyCharm template directory.',
    ),
    manual: bool = typer.Option(
        _DEFAULTS.manual,
        '--manual/--no-manual',
        help='Show the manual PyCharm settings checklist.',
    ),
    with_mcp: bool = typer.Option(
        _DEFAULTS.with_mcp,
        '--with-mcp',
        help='Run MCP doctor and home AI/Junie smoke checks.',
    ),
    python_cmd: str = typer.Option(
        _DEFAULTS.python_cmd,
        '--python',
        help='Python interpreter used for MCP commands.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        ide_dir=ide_dir,
        template_dir=template_dir,
        manual=manual,
        with_mcp=with_mcp,
        python_cmd=python_cmd,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run the audit."""
    root = repo_root()
    idea_dir = (root / args.ide_dir).resolve()
    template_dir = (root / args.template_dir).resolve()
    checks = _collect_auto_checks(root, idea_dir, template_dir)
    if args.with_mcp:
        checks.extend(_run_mcp_checks(root, python_cmd=args.python_cmd))
    return _emit_report(checks, manual=bool(args.manual))


def _collect_auto_checks(root: Path, idea_dir: Path, template_dir: Path) -> List[AuditCheck]:
    """Collect automated AI IDE checks."""
    return [
        _check_aiignore(root / '.aiignore'),
        _check_rule_file(
            root / '.aiassistant' / 'rules' / 'repo-baseline.md',
            required_fragments=('apply: always', 'AGENTS.md'),
            name='AI Assistant repo baseline rule',
        ),
        _check_rule_file(
            root / '.aiassistant' / 'rules' / 'self-review.md',
            required_fragments=('apply: always', 'findings'),
            name='AI Assistant self-review rule',
        ),
        _check_scoped_rule_pack(root / '.aiassistant' / 'rules'),
        _check_junie_template(template_dir / 'junie.xml'),
        _check_junie_local(idea_dir / 'junie.xml'),
        _check_junie_technologies(
            template_dir / 'JunieProjectTechnologies.xml',
            name='Tracked Junie technologies baseline',
        ),
        _check_junie_technologies(
            idea_dir / 'JunieProjectTechnologies.xml',
            name='Local Junie technologies baseline',
        ),
        _check_run_configs(template_dir / 'runConfigurations'),
    ]


def _run_mcp_checks(root: Path, *, python_cmd: str) -> List[AuditCheck]:
    """Run MCP doctor and home config smoke checks."""
    return [
        _run_subprocess_check(
            'MCP doctor',
            [python_cmd, '-m', 'di_effect_tooling.mcp', 'doctor'],
            cwd=root,
        ),
        _run_subprocess_check(
            'AI Assistant home MCP smoke',
            [python_cmd, '-m', 'di_effect_tooling.mcp', 'smoke', '--use-ai-config'],
            cwd=root,
        ),
        _run_subprocess_check(
            'Junie home MCP smoke',
            [python_cmd, '-m', 'di_effect_tooling.mcp', 'smoke', '--use-junie-config'],
            cwd=root,
        ),
    ]


def _check_aiignore(path: Path) -> AuditCheck:
    """Check the shared AI ignore file."""
    if not path.exists():
        return AuditCheck('AI ignore baseline', False, f'missing {path}')
    text = read_text(path, encoding='utf-8')
    missing = [item for item in _REQUIRED_AIIGNORE_PATTERNS if item not in text]
    if missing:
        return AuditCheck(
            'AI ignore baseline',
            False,
            'missing patterns: {0}'.format(', '.join(missing)),
        )
    return AuditCheck('AI ignore baseline', True, 'required noise boundaries present')


def _check_rule_file(path: Path, *, required_fragments: Tuple[str, ...], name: str) -> AuditCheck:
    """Check a tracked AI Assistant rule file."""
    if not path.exists():
        return AuditCheck(name, False, f'missing {path}')
    text = read_text(path, encoding='utf-8')
    if all(fragment in text for fragment in required_fragments):
        return AuditCheck(name, True, f'found {path.name}')
    return AuditCheck(name, False, f'{path.name} is missing expected baseline content')


def _check_scoped_rule_pack(path: Path) -> AuditCheck:
    """Check that the recommended scoped AI rule files are present."""
    missing = [name for name in _REQUIRED_SCOPED_RULE_FILES if not (path / name).exists()]
    if missing:
        return AuditCheck(
            'Scoped AI Assistant rule pack',
            False,
            'missing files: {0}'.format(', '.join(sorted(missing))),
        )
    return AuditCheck('Scoped AI Assistant rule pack', True, 'recommended scoped rules present')


def _load_junie_settings(path: Path) -> Optional[dict]:
    """Load Junie settings JSON from the XML wrapper."""
    if not path.exists():
        return None
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return None
    component = tree.getroot().find(".//component[@name='JunieProject']")
    if component is None:
        return None
    raw = (component.text or '').strip()
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _load_junie_technologies(path: Path) -> Optional[List[str]]:
    """Load explicitly enabled Junie technologies."""
    if not path.exists():
        return None
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return None
    values = []
    for option in tree.getroot().findall(".//component[@name='JunieProjectTechnologies']//option"):
        value = str(option.get('value') or '').strip()
        if value:
            values.append(value)
    return values


def _check_junie_template(path: Path) -> AuditCheck:
    """Check the tracked Junie template."""
    settings = _load_junie_settings(path)
    if settings is None:
        return AuditCheck('Tracked Junie guidance baseline', False, f'unreadable {path}')
    if settings.get('guidelinesPath') != 'AGENTS.md':
        return AuditCheck(
            'Tracked Junie guidance baseline',
            False,
            'guidelinesPath must be AGENTS.md',
        )
    unexpected = sorted(key for key in settings if key != 'guidelinesPath')
    if unexpected:
        return AuditCheck(
            'Tracked Junie guidance baseline',
            False,
            'template should not lock local Junie preferences: {0}'.format(', '.join(unexpected)),
        )
    return AuditCheck('Tracked Junie guidance baseline', True, 'guidelinesPath only')


def _check_junie_local(path: Path) -> AuditCheck:
    """Check the local Junie project file."""
    settings = _load_junie_settings(path)
    if settings is None:
        return AuditCheck('Local Junie guidance baseline', False, f'unreadable {path}')
    if settings.get('guidelinesPath') != 'AGENTS.md':
        return AuditCheck(
            'Local Junie guidance baseline',
            False,
            'guidelinesPath drifted from AGENTS.md',
        )
    return AuditCheck('Local Junie guidance baseline', True, 'guidelinesPath aligned')


def _check_junie_technologies(path: Path, *, name: str) -> AuditCheck:
    """Check that Junie keeps Python enabled."""
    values = _load_junie_technologies(path)
    if values is None:
        return AuditCheck(name, False, f'unreadable {path}')
    if 'junie.python' not in values:
        return AuditCheck(name, False, 'junie.python is not enabled')
    return AuditCheck(name, True, 'junie.python enabled')


def _check_run_configs(path: Path) -> AuditCheck:
    """Check that the shared AI/MCP run configurations exist."""
    missing = [name for name in _REQUIRED_TEMPLATE_RUN_CONFIGS if not (path / name).exists()]
    if missing:
        return AuditCheck(
            'Shared AI/MCP run configurations',
            False,
            'missing files: {0}'.format(', '.join(sorted(missing))),
        )
    return AuditCheck(
        'Shared AI/MCP run configurations', True, 'audit/install/smoke configs present'
    )


def _run_subprocess_check(name: str, command: List[str], *, cwd: Path) -> AuditCheck:
    """Run one subprocess-backed audit check."""
    result = run_command(command, cwd=cwd, capture_output=True)
    summary = _summarize_process_output(result.stdout or '', result.stderr or '')
    if result.returncode == 0:
        detail = 'passed'
        if summary:
            detail = 'passed: {0}'.format(summary)
        return AuditCheck(name, True, detail)
    detail = 'failed'
    if summary:
        detail = 'failed: {0}'.format(summary)
    return AuditCheck(name, False, detail)


def _summarize_process_output(stdout: str, stderr: str) -> str:
    """Summarize subprocess output to one line."""
    for stream in (stdout, stderr):
        for raw_line in stream.splitlines():
            line = raw_line.strip()
            if line:
                return line
    return ''


def _emit_report(checks: List[AuditCheck], *, manual: bool) -> int:
    """Emit the audit report."""
    failed = [check for check in checks if not check.ok]
    emit_line('AI IDE baseline checks passed.' if not failed else 'AI IDE baseline checks failed.')
    emit_line('Auto-checked items:')
    for check in checks:
        status = 'ok' if check.ok else 'fail'
        emit_line(f'[{status}] {check.name}: {check.detail}')
    if manual:
        emit_line('Manual PyCharm settings to confirm:')
        for item in _MANUAL_CHECKS:
            emit_line(f'- {item}')
        emit_line('Reference: docs/guides/reference/ide-tooling.md')
    return 0 if not failed else 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
