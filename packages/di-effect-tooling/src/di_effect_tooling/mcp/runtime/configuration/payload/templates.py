"""MCP payload templates.

Responsibility: resolve tracked template variables and render MCP JSON templates.
Usage: import from MCP install, smoke, and projection flows.
Boundary: template/env resolution only; no host normalization or payload merge behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Union

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import reject_utf8_bom
from di_effect_tooling.mcp.runtime.templating.template_env import build_repo_template_env_values
from di_effect_tooling.repo.env.files import load_env_file
from di_effect_tooling.repo.env.files import load_repo_env_values
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.paths.strings import normalize_pythonpath
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.runtime.paths.pythonpath import build_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

_TEMPLATE_PATH_DEFAULTS = {
    'SKILLS_DIR': ('skills',),
    'MEMORY_DB_PATH': ('var', 'tools', 'mcp', 'memory', 'memory.db'),
}

# ============================================================================
# Public API
# ============================================================================


def load_repo_example_template_env_values(root: Path) -> Dict[str, str]:
    """Load MCP example template values from tracked env SSOT only."""
    example_path = (root / TOOLS_ENV_EXAMPLE_REL_PATH).resolve()
    if not example_path.is_file():
        return {}
    try:
        repo_env = load_env_file(example_path)
    except (ConfigError, OSError):
        return {}
    return build_repo_template_env_values(
        root,
        repo_env,
        prefer_process_env=False,
        allow_process_env=False,
    )


def build_template_vars(repo_root: str, mcp_python: str) -> Dict[str, str]:
    """Return the template substitution mapping."""
    root_path = Path(repo_root)
    root = normalize_slash_path(repo_root)
    repo_template_env = _load_repo_template_env_values(root_path)
    pythonpath = build_pythonpath(root_path)
    pythonpath = normalize_pythonpath(pythonpath)
    template_vars = {
        'REPO_ROOT': root,
        'MCP_PYTHON': normalize_slash_path(mcp_python),
        'PATHSEP': os.pathsep,
        'REPO_PYTHONPATH': pythonpath,
    }
    for name, parts in _TEMPLATE_PATH_DEFAULTS.items():
        template_vars[name] = normalize_slash_path(str(root_path.joinpath(*parts)))
    template_vars.update(repo_template_env)
    return template_vars


def render_template_text(template: str, repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Render an MCP server config template from text."""
    template = reject_utf8_bom(template, source='MCP template text')
    mapping = build_template_vars(repo_root, mcp_python)
    for key, value in mapping.items():
        template = template.replace(f'${{{key}}}', value)
    return parse_json_mapping(template)


def render_template(path: Union[str, Path], repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Load and interpolate an MCP server config template."""
    template_path = Path(path)
    template = read_text_optional(template_path, encoding='utf-8', default='')
    return render_template_text(template, repo_root, mcp_python)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_repo_template_env_values(root: Path) -> Dict[str, str]:
    repo_env = load_repo_env_values(root)
    return build_repo_template_env_values(
        root,
        repo_env,
        prefer_process_env=False,
        allow_process_env=True,
    )
