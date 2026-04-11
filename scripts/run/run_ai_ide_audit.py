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
from di_effect_tooling.mcp.runtime.clients import default_ai_path
from di_effect_tooling.mcp.runtime.clients import default_junie_path
from di_effect_tooling.mcp.runtime.pycharm import resolve_pycharm_root
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_WORK_TRACKING_PROVIDER = single_master_provider()
_WORK_TRACKING_PROFILE = mcp_profile_for_provider(_WORK_TRACKING_PROVIDER)
_WORK_TRACKING_PROVIDER_LABEL = {
    'control_plane': 'control-plane',
    'gitlab': 'GitLab',
    'youtrack': 'YouTrack',
}.get(_WORK_TRACKING_PROVIDER, _WORK_TRACKING_PROVIDER.replace('_', ' '))
_WORK_TRACKING_MCP_PROVIDER = (
    _WORK_TRACKING_PROVIDER if is_adapter_only_provider(_WORK_TRACKING_PROVIDER) else 'none'
)
_WORK_TRACKING_MCP_PROVIDER_LABEL = {
    'gitlab': 'GitLab',
    'youtrack': 'YouTrack',
}.get(_WORK_TRACKING_MCP_PROVIDER, _WORK_TRACKING_MCP_PROVIDER.replace('_', ' '))


_DEFAULTS = SimpleNamespace(
    ide_dir='.idea',
    template_dir='.config/ide/pycharm',
    manual=True,
    with_mcp=False,
    pycharm_config_root=None,
    python_cmd=sys.executable,
)

_REQUIRED_AIIGNORE_PATTERNS = ('.idea/', 'var/', '.ai/mcp/mcp.json')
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
    'run_ide_apply.xml',
    'run_ide_check.xml',
    'run_mcp_ai_install.xml',
    'run_mcp_ai_smoke.xml',
    'run_mcp_doctor.xml',
    'run_mcp_junie_install.xml',
    'run_mcp_junie_smoke.xml',
)
_REQUIRED_RUN_CONFIG_SNIPPETS = {
    'run_mcp_ai_install.xml': (f'--clients ai --profile {_WORK_TRACKING_PROFILE} --skip-pycharm'),
    'run_mcp_junie_install.xml': (
        f'--clients junie --profile {_WORK_TRACKING_PROFILE} --skip-pycharm'
    ),
    'run_mcp_doctor.xml': (f'doctor --profile {_WORK_TRACKING_PROFILE}'),
}
_MCP_RUNTIME_CHECK_NAMES = frozenset(
    ('MCP doctor', 'AI Assistant home MCP smoke', 'Junie home MCP smoke')
)
_MCP_REFRESH_COMMANDS = (
    f'just ai-ide-refresh profile={_WORK_TRACKING_PROFILE}',
    f'python -m di_effect_tooling.mcp install --clients ai --profile {_WORK_TRACKING_PROFILE} --skip-pycharm',
    f'python -m di_effect_tooling.mcp install --clients junie --profile {_WORK_TRACKING_PROFILE} --skip-pycharm',
    f'python -m scripts.sync.sync_local_mcp_config --profile {_WORK_TRACKING_PROFILE}',
    f'just _mcp args="doctor --profile {_WORK_TRACKING_PROFILE} --json"',
    'python -m scripts.run.run_work_tracking_provider '
    f'--provider {_WORK_TRACKING_PROVIDER} --require-runtime --json-output',
    'python -m scripts.run.run_ai_ide_audit --with-mcp --no-manual',
)


class AuditCheck(NamedTuple):
    """One audit result."""

    name: str
    ok: bool
    detail: str


class AdvisoryItem(NamedTuple):
    """One detected local user setting."""

    name: str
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
    pycharm_config_root: Optional[str] = typer.Option(
        _DEFAULTS.pycharm_config_root,
        '--pycharm-config-root',
        help='User-level PyCharm config root. Auto-detect when omitted.',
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
        pycharm_config_root=pycharm_config_root,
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
    advisories = _collect_local_user_advisories(
        idea_dir,
        pycharm_config_root=getattr(args, 'pycharm_config_root', None),
    )
    if args.with_mcp:
        checks.extend(_run_mcp_checks(root, python_cmd=args.python_cmd))
    return _emit_report(checks, manual=bool(args.manual), advisories=advisories)


def _manual_checks() -> Tuple[str, ...]:
    """Return the manual IDE checklist with work-tracking guidance."""
    if _WORK_TRACKING_MCP_PROVIDER == 'none':
        mcp_guidance = (
            'AI Assistant MCP: keep repo MCP servers at Project level, auto-enable new/changed '
            'servers, and keep the shared {0} profile aligned with the repo-local {1} '
            'baseline; external work-tracking overlays stay optional unless you enable them '
            'intentionally.'
        ).format(_WORK_TRACKING_PROFILE, _WORK_TRACKING_PROVIDER_LABEL)
        junie_guidance = (
            'Junie: prefer AI Chat entrypoint, keep guidelines path at AGENTS.md, keep Python '
            'enabled, and keep the shared {0} profile aligned with the repo-local {1} baseline '
            'unless you intentionally enable an external work-tracking overlay.'
        ).format(_WORK_TRACKING_PROFILE, _WORK_TRACKING_PROVIDER_LABEL)
    else:
        mcp_guidance = (
            'AI Assistant MCP: keep repo MCP servers at Project level, auto-enable '
            'new/changed servers, and keep {0} available through the shared {1} profile.'
        ).format(_WORK_TRACKING_MCP_PROVIDER_LABEL, _WORK_TRACKING_PROFILE)
        junie_guidance = (
            'Junie: prefer AI Chat entrypoint, keep guidelines path at AGENTS.md, keep Python '
            'enabled, and keep {0} available through the shared {1} profile unless work '
            'tracking is intentionally disabled.'
        ).format(_WORK_TRACKING_MCP_PROVIDER_LABEL, _WORK_TRACKING_PROFILE)
    return (
        'AI Assistant: enable Project rules and attach .aiassistant/rules/repo-baseline.md as Always.',
        'AI Assistant: set Path to rules for AI Self-Review = .aiassistant/rules/self-review.md.',
        'AI Assistant: attach .aiassistant/rules/python-implementation.md by file patterns = packages/**, scripts/**, tests/**, conftest.py, sitecustomize.py.',
        'AI Assistant: attach .aiassistant/rules/docs-governance.md by file patterns = docs/**, rules/**.',
        'AI Assistant: attach .aiassistant/rules/openspec-workflow.md by file patterns = openspec/**.',
        'AI Assistant: attach .aiassistant/rules/mcp-tooling.md by file patterns = .config/tooling/mcp/**, tools/mcp/**, .ai/mcp/**, packages/di-effect-tooling/src/di_effect_tooling/mcp/**.',
        'AI Assistant: enable usage restrictions from .aiignore and keep Codebase mode on for repo-wide work.',
        mcp_guidance,
        junie_guidance,
        'Junie: use Ask for analysis, Code for implementation, and keep the default question rate unless low interruption matters more.',
        'Junie: prefer Action Allowlist before Brave mode and enable semantic indexing for large-repo work.',
        'Models: keep JetBrains AI active for full feature coverage, keep Junie on the default recommended model unless you have a measured reason to pin one, and enable tool calling for OpenAI-compatible providers.',
        'Completion: use cloud completion for primary repo file types, keep completion mode Focused, and tune Next edit suggestions locally.',
        'Prompting: use Prompt Library for recurring repo tasks instead of duplicating long prompts in chat history.',
    )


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
        _check_run_configs(
            template_dir / 'runConfigurations',
            name='Shared AI/MCP run configurations',
        ),
        _check_run_configs(
            idea_dir / 'runConfigurations',
            name='Local AI/MCP run configurations',
        ),
    ]


def _run_mcp_checks(root: Path, *, python_cmd: str) -> List[AuditCheck]:
    """Run MCP doctor and home config smoke checks."""
    env = apply_pythonpath(root=root)
    return [
        _run_subprocess_check(
            'MCP doctor',
            [
                python_cmd,
                '-m',
                'di_effect_tooling.mcp',
                'doctor',
                '--profile',
                _WORK_TRACKING_PROFILE,
            ],
            cwd=root,
            env=env,
        ),
        _run_subprocess_check(
            'AI Assistant home MCP smoke',
            [
                python_cmd,
                '-m',
                'di_effect_tooling.mcp',
                'smoke',
                '--ensure-venv',
                '--use-ai-config',
            ],
            cwd=root,
            env=env,
        ),
        _run_subprocess_check(
            'Junie home MCP smoke',
            [
                python_cmd,
                '-m',
                'di_effect_tooling.mcp',
                'smoke',
                '--ensure-venv',
                '--use-junie-config',
            ],
            cwd=root,
            env=env,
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


def _check_run_configs(path: Path, *, name: str) -> AuditCheck:
    """Check that the required AI/MCP run configurations exist."""
    missing = [name for name in _REQUIRED_TEMPLATE_RUN_CONFIGS if not (path / name).exists()]
    if missing:
        return AuditCheck(
            name,
            False,
            'missing files: {0}'.format(', '.join(sorted(missing))),
        )
    drifted = []
    for config_name, expected_snippet in _REQUIRED_RUN_CONFIG_SNIPPETS.items():
        text = read_text(path / config_name, encoding='utf-8')
        if expected_snippet not in text:
            drifted.append('{0} must include {1}'.format(config_name, expected_snippet))
    if drifted:
        return AuditCheck(
            name,
            False,
            'profile drift: {0}'.format('; '.join(drifted)),
        )
    return AuditCheck(name, True, 'audit/install/smoke configs present')


def _collect_local_user_advisories(
    idea_dir: Path,
    *,
    pycharm_config_root: Optional[str],
) -> List[AdvisoryItem]:
    """Collect detected project-local and user-level PyCharm AI settings."""
    advisories = [
        AdvisoryItem(
            'Junie project question frequency',
            _describe_junie_question_frequency(idea_dir / 'junie.xml'),
        ),
        AdvisoryItem(
            'Repo-local project MCP',
            _describe_work_tracking_mcp_config(idea_dir.parent / '.ai' / 'mcp' / 'mcp.json'),
        ),
        AdvisoryItem(
            'AI Assistant home MCP config',
            _describe_work_tracking_mcp_config(Path(default_ai_path())),
        ),
        AdvisoryItem(
            'Junie home MCP config',
            _describe_work_tracking_mcp_config(Path(default_junie_path())),
        ),
    ]
    try:
        config_root = Path(resolve_pycharm_root(override=pycharm_config_root))
    except ValueError as exc:
        advisories.append(
            AdvisoryItem(
                'PyCharm user config root',
                'unavailable: {0}'.format(exc),
            )
        )
        return advisories

    advisories.append(AdvisoryItem('PyCharm user config root', str(config_root)))
    options_dir = config_root / 'options'
    advisories.extend(
        [
            AdvisoryItem(
                'Junie user model',
                _describe_junie_user_model(options_dir / 'junie.xml'),
            ),
            AdvisoryItem(
                'AI Assistant MCP auto-enable',
                _describe_toggle(
                    _load_component_attr(
                        options_dir / 'llm.mcpServers.xml',
                        component_name='McpApplicationServerCommands',
                        attr_name='autoEnableExternalChanges',
                    ),
                    enabled='enabled',
                    disabled='disabled',
                ),
            ),
            AdvisoryItem(
                'PyCharm enabled MCP commands',
                _describe_pycharm_enabled_mcp_commands(options_dir / 'llm.mcpServers.xml'),
            ),
            AdvisoryItem(
                'PyCharm MCP server',
                _describe_pycharm_mcp_server(options_dir / 'mcpServer.xml'),
            ),
            AdvisoryItem(
                'AI Assistant custom prompts',
                _describe_prompt_library(options_dir / 'AIAssistantPromptLibraryStorage.xml'),
            ),
        ]
    )
    return advisories


def _describe_junie_question_frequency(path: Path) -> str:
    """Describe the current local Junie question frequency."""
    settings = _load_junie_settings(path)
    if settings is None:
        return 'unknown'
    value = settings.get('questionFrequencyLevel')
    if not isinstance(value, str) or not value.strip():
        return 'default / not explicitly set'
    return value.strip()


def _describe_work_tracking_mcp_config(path: Path) -> str:
    """Describe whether one MCP config payload exposes the selected work-tracking provider."""
    if not path.exists():
        return 'not rendered'
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return 'unreadable'
    if not isinstance(payload, dict):
        return 'invalid payload'
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return 'invalid payload'
    if _WORK_TRACKING_MCP_PROVIDER == 'none':
        unexpected = [
            _provider_label(provider)
            for provider in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
            if provider in servers
        ]
        if unexpected:
            return 'unexpected work-tracking overlay(s): {0} ({1} server(s))'.format(
                ', '.join(unexpected),
                len(servers),
            )
        return 'no external work-tracking overlay expected ({0} server(s))'.format(len(servers))
    if _WORK_TRACKING_MCP_PROVIDER in servers:
        return '{0} enabled ({1} server(s))'.format(
            _WORK_TRACKING_MCP_PROVIDER_LABEL,
            len(servers),
        )
    return 'missing {0} ({1} server(s))'.format(
        _WORK_TRACKING_MCP_PROVIDER_LABEL,
        len(servers),
    )


def _describe_pycharm_enabled_mcp_commands(path: Path) -> str:
    """Describe whether PyCharm currently enables the selected work-tracking MCP command."""
    enabled_names = _load_enabled_pycharm_mcp_commands(path)
    if enabled_names is None:
        return 'unknown'
    if not enabled_names:
        return 'none enabled'
    preview = ', '.join(enabled_names[:5])
    if len(enabled_names) > 5:
        preview = '{0}, ...'.format(preview)
    if _WORK_TRACKING_MCP_PROVIDER == 'none':
        unexpected = [
            _provider_label(provider)
            for provider in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
            if provider in enabled_names
        ]
        if unexpected:
            return 'unexpected work-tracking command(s): {0} ({1} enabled: {2})'.format(
                ', '.join(unexpected),
                len(enabled_names),
                preview,
            )
        return 'no external work-tracking command expected ({0} enabled: {1})'.format(
            len(enabled_names),
            preview,
        )
    if _WORK_TRACKING_MCP_PROVIDER in enabled_names:
        return '{0} enabled ({1} enabled: {2})'.format(
            _WORK_TRACKING_MCP_PROVIDER_LABEL,
            len(enabled_names),
            preview,
        )
    return 'missing {0} ({1} enabled: {2})'.format(
        _WORK_TRACKING_MCP_PROVIDER_LABEL,
        len(enabled_names),
        preview,
    )


def _provider_label(provider: str) -> str:
    """Return one human-readable work-tracking provider label."""
    return {
        'control_plane': 'control-plane',
        'gitlab': 'GitLab',
        'youtrack': 'YouTrack',
    }.get(provider, provider.replace('_', ' '))


def _describe_junie_user_model(path: Path) -> str:
    """Describe the current user-level Junie model selection."""
    model = _load_component_option(path, component_name='JunieProject', option_name='model')
    if model is None:
        return 'default recommended model'
    return model


def _describe_pycharm_mcp_server(path: Path) -> str:
    """Describe the user-level PyCharm MCP server toggles."""
    enabled = _describe_toggle(
        _load_component_option(
            path, component_name='McpServerSettings', option_name='enableMcpServer'
        ),
        enabled='enabled',
        disabled='disabled',
    )
    brave_mode = _describe_toggle(
        _load_component_option(
            path, component_name='McpServerSettings', option_name='enableBraveMode'
        ),
        enabled='enabled',
        disabled='disabled',
    )
    return 'server {0}, Brave mode {1}'.format(enabled, brave_mode)


def _describe_prompt_library(path: Path) -> str:
    """Describe the current custom prompt count."""
    count = _count_custom_prompts(path)
    if count is None:
        return 'unknown'
    return '{0} custom prompt(s)'.format(count)


def _describe_toggle(value: Optional[str], *, enabled: str, disabled: str) -> str:
    """Normalize a persisted boolean-like value into a report label."""
    if value is None:
        return 'unknown'
    normalized = value.strip().lower()
    if normalized == 'true':
        return enabled
    if normalized == 'false':
        return disabled
    return value


def _load_component_attr(
    path: Path,
    *,
    component_name: str,
    attr_name: str,
) -> Optional[str]:
    """Load one component attribute from a small IDE XML file."""
    component = _load_component(path, component_name=component_name)
    if component is None:
        return None
    value = component.get(attr_name)
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped or None


def _load_component_option(
    path: Path,
    *,
    component_name: str,
    option_name: str,
) -> Optional[str]:
    """Load one component option value from a small IDE XML file."""
    component = _load_component(path, component_name=component_name)
    if component is None:
        return None
    option = component.find("option[@name='{0}']".format(option_name))
    if option is None:
        return None
    value = option.get('value')
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped or None


def _load_component(path: Path, *, component_name: str) -> Optional[ET.Element]:
    """Load one named XML component from a small IDE XML file."""
    if not path.exists():
        return None
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return None
    return tree.getroot().find(".//component[@name='{0}']".format(component_name))


def _count_custom_prompts(path: Path) -> Optional[int]:
    """Count custom Prompt Library entries, excluding built-ins."""
    if not path.exists():
        return None
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return None
    count = 0
    for prompt in tree.getroot().findall('.//AIAssistantStoredPrompt'):
        built_in = None
        for option in prompt.findall("option[@name='builtIn']"):
            built_in = option.get('value')
            break
        if str(built_in or '').strip().lower() != 'true':
            count += 1
    return count


def _load_enabled_pycharm_mcp_commands(path: Path) -> Optional[List[str]]:
    """Load enabled PyCharm MCP command names from the user-level llm.mcpServers.xml file."""
    component = _load_component(path, component_name='McpApplicationServerCommands')
    if component is None:
        return None
    commands = component.find('commands')
    if commands is None:
        return []
    enabled_names = []
    for entry in commands.findall('McpServerConfigurationProperties'):
        name = ''
        enabled = False
        for option in entry.findall('option'):
            option_name = str(option.get('name') or '').strip()
            option_value = str(option.get('value') or '').strip()
            if option_name == 'name':
                name = option_value
            elif option_name == 'enabled':
                enabled = option_value.lower() == 'true'
        if enabled and name:
            enabled_names.append(name)
    return sorted(set(enabled_names))


def _run_subprocess_check(
    name: str,
    command: List[str],
    *,
    cwd: Path,
    env: Optional[dict] = None,
) -> AuditCheck:
    """Run one subprocess-backed audit check."""
    result = run_command(command, cwd=cwd, env=env, capture_output=True)
    summary = _summarize_process_output(
        result.stdout or '',
        result.stderr or '',
        failed=result.returncode != 0,
    )
    if result.returncode == 0:
        detail = 'passed'
        if summary:
            detail = 'passed: {0}'.format(summary)
        return AuditCheck(name, True, detail)
    detail = 'failed'
    if summary:
        detail = 'failed: {0}'.format(summary)
    return AuditCheck(name, False, detail)


def _summarize_process_output(stdout: str, stderr: str, *, failed: bool) -> str:
    """Summarize subprocess output to one line."""
    if failed:
        for stream in (stdout, stderr):
            summary = _summarize_failed_json_payload(stream)
            if summary:
                return summary
        for stream in (stderr, stdout):
            lines = [raw_line.strip() for raw_line in stream.splitlines() if raw_line.strip()]
            if lines:
                return lines[-1]
    for stream in (stdout, stderr):
        for raw_line in stream.splitlines():
            line = raw_line.strip()
            if line:
                return line
    return ''


def _summarize_failed_json_payload(stream: str) -> str:
    """Summarize one JSON result payload by extracting failed entries when present."""
    text = str(stream or '').strip()
    if not text:
        return ''
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return ''
    if not isinstance(payload, list):
        return ''
    failed_items = []
    for entry in payload:
        if not isinstance(entry, dict) or bool(entry.get('ok', False)):
            continue
        name = str(entry.get('name') or 'server').strip() or 'server'
        detail = str(entry.get('error') or entry.get('detail') or '').strip()
        failed_items.append('{0}: {1}'.format(name, detail) if detail else name)
    if not failed_items:
        return ''
    summary = '; '.join(failed_items[:2])
    if len(failed_items) > 2:
        summary = '{0}; ...'.format(summary)
    return summary


def _emit_report(
    checks: List[AuditCheck],
    *,
    manual: bool,
    advisories: Optional[List[AdvisoryItem]] = None,
) -> int:
    """Emit the audit report."""
    failed = [check for check in checks if not check.ok]
    mcp_runtime_failed = any(check.name in _MCP_RUNTIME_CHECK_NAMES for check in failed)
    emit_line('AI IDE baseline checks passed.' if not failed else 'AI IDE baseline checks failed.')
    emit_line('Auto-checked items:')
    for check in checks:
        status = 'ok' if check.ok else 'fail'
        emit_line(f'[{status}] {check.name}: {check.detail}')
    advisory_items = advisories or []
    if advisory_items:
        emit_line('Detected local PyCharm AI settings:')
        for item in advisory_items:
            emit_line(f'- {item.name}: {item.detail}')
    if mcp_runtime_failed:
        emit_line('Suggested MCP refresh commands:')
        for item in _MCP_REFRESH_COMMANDS:
            emit_line(f'- {item}')
    if manual:
        emit_line('Manual PyCharm settings to confirm:')
        for item in _manual_checks():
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
