"""Config helpers for MCP tooling."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Union

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text

from .paths import build_repo_pythonpath
from .paths import normalize_pythonpath
from .paths import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'merge_mcp_config',
    'merge_mcp_config_file',
    'read_json',
    'render_template',
    'write_json',
]
