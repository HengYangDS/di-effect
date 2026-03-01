#!/usr/bin/env python
"""Install di-effect MCP servers for supported clients.

Responsibility: Configure MCP server entries for IDE and local clients.
Usage: Run directly to provision MCP client config and venv.
Boundary: Reads/writes client config files and installs dependencies.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
_PKG_PATHS = [
    REPO_ROOT / 'packages' / 'di-effect-cli' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-core' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-compat' / 'src',
    REPO_ROOT / 'packages' / 'di-effect-stdlib' / 'src',
    REPO_ROOT,
]
for _path in _PKG_PATHS:
    _path_str = str(_path)
    if _path_str not in sys.path and _path.exists():
        sys.path.insert(0, _path_str)
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from shared import _default_ai_path  # noqa: E402
from shared import _default_junie_path  # noqa: E402
from shared import _default_pycharm_root  # noqa: E402
from shared import _default_repo_root  # noqa: E402
from shared import _ensure_dir  # noqa: E402
from shared import _ensure_venv  # noqa: E402
from shared import _load_template  # noqa: E402
from shared import _python_version  # noqa: E402
from shared import _read_json  # noqa: E402
from shared import _write_json  # noqa: E402

from di_effect_cli.runtime import run_app  # noqa: E402
from di_effect_cli.runtime import typer  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402

# ============================================================================
# Config
# ============================================================================

SERVER_NAMES = ['di-effect-ssot', 'di-effect-runbook', 'di-effect-agents']

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Install di-effect MCP servers.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    repo_root: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root (defaults to auto-detected).',
    ),
    pycharm_config_root: Optional[str] = typer.Option(
        None,
        '--pycharm-config-root',
        help='PyCharm config root (defaults to platform-specific path).',
    ),
    junie_config: Optional[str] = typer.Option(
        None,
        '--junie-config',
        help='Junie MCP config path (defaults to ~/.junie/mcp/mcp.json).',
    ),
    ai_config: Optional[str] = typer.Option(
        None,
        '--ai-config',
        help='AI Assistant MCP config path (defaults to ~/.ai/mcp/mcp.json).',
    ),
    skip_venv: bool = typer.Option(
        False,
        '--skip-venv',
        help='Skip creating the MCP venv.',
    ),
    skip_pycharm: bool = typer.Option(
        False,
        '--skip-pycharm',
        help='Skip updating PyCharm MCP settings.',
    ),
    skip_ai: bool = typer.Option(
        False,
        '--skip-ai',
        help='Skip updating the AI Assistant MCP config.',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter to use when creating the MCP venv.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter (used with --skip-venv).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Install MCP server configs for supported clients.

    Args:
        ctx (typer.Context): Typer context.
        repo_root (Optional[str]): Repository root override.
        pycharm_config_root (Optional[str]): PyCharm config root override.
        junie_config (Optional[str]): Junie MCP config path override.
        ai_config (Optional[str]): AI Assistant MCP config path override.
        skip_venv (bool): Whether to skip MCP venv creation.
        skip_pycharm (bool): Whether to skip PyCharm config updates.
        skip_ai (bool): Whether to skip AI Assistant config updates.
        python_cmd (str): Python interpreter for venv creation.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        config_path (Optional[str]): Shared config path override.
        config_section (Optional[str]): Shared config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.

    Raises:
        SystemExit: If prerequisites are missing or incompatible.
    """
    args = SimpleNamespace(
        repo_root=repo_root,
        pycharm_config_root=pycharm_config_root,
        junie_config=junie_config,
        ai_config=ai_config,
        skip_venv=skip_venv,
        skip_pycharm=skip_pycharm,
        skip_ai=skip_ai,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    repo_root = args.repo_root or str(_default_repo_root())
    pycharm_config_root = args.pycharm_config_root or _default_pycharm_root()
    junie_config = args.junie_config or _default_junie_path()
    ai_config = args.ai_config or _default_ai_path()

    repo_root_abs = os.path.abspath(repo_root)
    template_path = os.path.join(repo_root_abs, 'tools', 'mcp', 'mcp.json')
    if not os.path.exists(template_path):
        raise SystemExit('Template not found: %s' % template_path)

    if args.skip_venv:
        resolved_mcp_python = args.mcp_python or args.python_cmd
    else:
        major, minor = _python_version(args.python_cmd)
        if (major, minor) < (3, 10):
            raise SystemExit(
                'Python >= 3.10 required for MCP venv. '
                'Run with a 3.10+ interpreter or pass --skip-venv --mcp-python <path>.'
            )
        venv_path = os.path.join(repo_root_abs, 'var', 'venvs', 'mcp')
        resolved_mcp_python = _ensure_venv(venv_path, args.python_cmd)

    template = _load_template(template_path, repo_root_abs, resolved_mcp_python)
    _merge_mcp_config(junie_config, template)
    if not args.skip_ai:
        _merge_mcp_config(ai_config, template)

    if not args.skip_pycharm:
        _update_pycharm(pycharm_config_root, SERVER_NAMES)

    print('MCP setup complete.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _merge_mcp_config(target_path: str, template: Dict[str, object]) -> None:
    """Merge MCP server definitions into a target config file.

    Args:
        target_path (str): Target MCP config path.
        template (Dict[str, object]): MCP config template.
    """
    existing = _read_json(target_path)
    if existing is None:
        existing = {'mcpServers': {}}
    if 'mcpServers' not in existing:
        existing['mcpServers'] = {}
    for name, config in template.get('mcpServers', {}).items():
        existing['mcpServers'][name] = config
    _ensure_dir(os.path.dirname(target_path))
    _write_json(target_path, existing)


def _update_pycharm(config_root: str, server_names: list) -> None:
    """Ensure MCP servers are enabled in PyCharm configuration.

    Args:
        config_root (str): PyCharm config root.
        server_names (list): MCP server names to enable.
    """
    import xml.etree.ElementTree as ET

    options_dir = os.path.join(config_root, 'options')
    _ensure_dir(options_dir)
    xml_path = os.path.join(options_dir, 'llm.mcpServers.xml')
    if os.path.exists(xml_path):
        tree = ET.parse(xml_path)
        root = tree.getroot()
    else:
        root = ET.Element('application')
        component = ET.SubElement(root, 'component')
        component.set('name', 'McpApplicationServerCommands')
        component.set('modifiable', 'true')
        component.set('autoEnableExternalChanges', 'true')
        ET.SubElement(component, 'commands')
        ET.SubElement(component, 'urls')
        tree = ET.ElementTree(root)
    commands = root.find('.//commands')
    if commands is None:
        commands = ET.SubElement(root, 'commands')

    for name in server_names:
        existing = commands.findall('McpServerConfigurationProperties')
        found = False
        for entry in existing:
            name_node = entry.find("option[@name='name']")
            if name_node is not None and name_node.get('value') == name:
                enabled_node = entry.find("option[@name='enabled']")
                if enabled_node is not None:
                    enabled_node.set('value', 'true')
                found = True
                break
        if found:
            continue
        entry = ET.SubElement(commands, 'McpServerConfigurationProperties')
        allowed = ET.SubElement(entry, 'option')
        allowed.set('name', 'allowedToolsNames')
        enabled = ET.SubElement(entry, 'option')
        enabled.set('name', 'enabled')
        enabled.set('value', 'true')
        name_node = ET.SubElement(entry, 'option')
        name_node.set('name', 'name')
        name_node.set('value', name)

    tree.write(xml_path, encoding='utf-8', xml_declaration=False)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
