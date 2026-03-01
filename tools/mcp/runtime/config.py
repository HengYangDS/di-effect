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

from .paths import _build_repo_pythonpath
from .paths import _normalize_pythonpath
from .paths import _normalize_slash_path

# ============================================================================
# Helpers
# ============================================================================


def _read_json(path: Union[str, Path]) -> Optional[object]:
    """Read JSON from a file path or return None if empty or missing."""
    file_path = Path(path)
    raw = read_text_optional(file_path, encoding='utf-8-sig', default='')
    if not raw.strip():
        return None
    return json.loads(raw)
