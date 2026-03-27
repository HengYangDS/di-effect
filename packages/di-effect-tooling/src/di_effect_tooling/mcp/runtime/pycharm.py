"""PyCharm MCP configuration helpers.

Responsibility: Resolve PyCharm config roots and enable MCP servers.
Usage: Call update_pycharm_servers from MCP install flows.
Boundary: Writes IDE XML config only; no MCP execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.mcp.runtime.jetbrains_paths import JETBRAINS_CONFIG_HOME_ENV
from di_effect_tooling.mcp.runtime.jetbrains_paths import XDG_CONFIG_HOME_ENV
from di_effect_tooling.mcp.runtime.jetbrains_paths import resolve_jetbrains_config_base

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'default_pycharm_root',
    'resolve_pycharm_root',
    'update_pycharm_servers',
    'XDG_CONFIG_HOME_ENV',
]

# ============================================================================
# Types and Constants
# ============================================================================

PYCHARM_PREFIX = 'PyCharm'
PYCHARM_CONFIG_ROOT_ENV = 'PYCHARM_CONFIG_ROOT'
PYCHARM_VERSION_ENV = 'PYCHARM_VERSION'

# ============================================================================
# Public API
# ============================================================================


def default_pycharm_root(version: Optional[str] = None) -> str:
    """Return the default PyCharm config root for the host platform.

    Args:
        version (Optional[str]): Explicit PyCharm version override.

    Returns:
        str: PyCharm config root path.

    Raises:
        ValueError: Raised when the operation fails.
    """
    env_root = os.environ.get(PYCHARM_CONFIG_ROOT_ENV)
    if env_root:
        return env_root
    base = os.environ.get(JETBRAINS_CONFIG_HOME_ENV) or _jetbrains_base()
    candidates = _pycharm_candidates(base)
    env_version = os.environ.get(PYCHARM_VERSION_ENV)
    if version is None and not env_version and candidates:
        return os.path.join(base, _select_best_version(candidates))
    target = version or env_version
    if candidates:
        if target is None:
            return os.path.join(base, _select_best_version(candidates))
        if target in candidates:
            return os.path.join(base, target)
        return os.path.join(base, _select_best_version(candidates))
    if target is None:
        message = (
            'No installed PyCharm config directory was found under {0}. '
            'Set PYCHARM_VERSION or pass --pycharm-config-root / PYCHARM_CONFIG_ROOT explicitly.'
        ).format(base)
        raise ValueError(message)
    return os.path.join(base, target)


def resolve_pycharm_root(override: Optional[str] = None) -> str:
    """Resolve the PyCharm config root, honoring explicit overrides.

    Args:
        override (Optional[str]): Explicit config root override.

    Returns:
        str: Resolved PyCharm config root.
    """
    return override or default_pycharm_root()


def update_pycharm_servers(config_root: str, server_names: Iterable[str]) -> str:
    """Ensure MCP servers are enabled in PyCharm configuration.

    Args:
        config_root (str): PyCharm config root path.
        server_names (Iterable[str]): MCP server names to enable.

    Returns:
        str: Path to the updated XML file.
    """
    options_dir = os.path.join(config_root, 'options')
    os.makedirs(options_dir, exist_ok=True)
    xml_path = os.path.join(options_dir, 'llm.mcpServers.xml')
    if os.path.exists(xml_path):
        tree = ET.parse(xml_path)  # noqa: S314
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
        entries = commands.findall('McpServerConfigurationProperties')
        found = False
        for entry in entries:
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
        ET.SubElement(entry, 'option').set('name', 'allowedToolsNames')
        enabled = ET.SubElement(entry, 'option')
        enabled.set('name', 'enabled')
        enabled.set('value', 'true')
        name_node = ET.SubElement(entry, 'option')
        name_node.set('name', 'name')
        name_node.set('value', name)
    tree.write(xml_path, encoding='utf-8', xml_declaration=False)
    return xml_path


# ============================================================================
# Private Helpers
# ============================================================================


def _jetbrains_base() -> str:
    home = Path(os.path.expanduser('~'))
    return str(resolve_jetbrains_config_base(platform=str(sys.platform), env=os.environ, home=home))


def _pycharm_candidates(base: str) -> List[str]:
    if not os.path.isdir(base):
        return []
    return [name for name in os.listdir(base) if name.startswith(PYCHARM_PREFIX)]


def _select_best_version(candidates: Iterable[str]) -> str:
    return sorted(candidates, key=_version_key, reverse=True)[0]


def _version_key(name: str) -> Tuple[int, ...]:
    digits = re.findall(r'\d+', name)
    if not digits:
        return (0,)
    return tuple(int(part) for part in digits)
