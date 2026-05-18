"""Module-name shape rules for module-layout governance.

Responsibility: detect governed Python modules whose flat filenames hide semantic hierarchy.
Usage: import from the module-layout checker when validating path-level module shape.
Boundary: path/name analysis only; no filesystem scanning or report rendering.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.policy_parsing import as_level
from di_effect_tooling.repo.module_layout.policy_parsing import as_limit
from di_effect_tooling.repo.module_layout.policy_parsing import string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_MAX_STEM_LENGTH = 42
DEFAULT_MAX_TOKEN_COUNT = 5
AUTHORITY_ID_PREFIX_RE = re.compile(r'^(?:adr|dec|bp|co|eco|ir|aar)_\d{3}_')

# ============================================================================
# Public API
# ============================================================================


def module_name_shape_violations(
    path: Path,
    context: str,
    schema: dict,
    *,
    targeted: bool,
) -> Tuple[List[str], List[str]]:
    """Return name-shape issues and warnings for one governed module path."""
    config = _name_shape_config(schema)
    if config is None:
        return [], []
    if _targeted_only(config) and not targeted:
        return [], []
    message = _path_name_shape_message(path, context, config)
    if message is None:
        return [], []
    if _result_level(config) == 'warning':
        return [], [message]
    return [message], []


# ============================================================================
# Private Helpers
# ============================================================================


def _name_shape_config(schema: dict) -> Optional[dict]:
    raw = schema.get('name_shape')
    if not isinstance(raw, dict):
        return None
    enabled = raw.get('enabled', True)
    if isinstance(enabled, bool) and not enabled:
        return None
    return raw


def _contexts(config: dict) -> Tuple[str, ...]:
    values = []
    for item in string_tuple(config.get('contexts')):
        if item not in values:
            values.append(item)
    return tuple(values) or ('library',)


def _configured_limit(config: dict, key: str, default: int) -> int:
    value = as_limit(config.get(key))
    return value or default


def _result_level(config: dict) -> str:
    return 'warning' if as_level(config.get('level')) == 'warning' else 'error'


def _targeted_only(config: dict) -> bool:
    raw = config.get('targeted_only')
    if isinstance(raw, bool):
        return raw
    return True


def _path_name_shape_message(path: Path, context: str, config: dict) -> Optional[str]:
    if path.name in {'__init__.py', '__main__.py'}:
        return None
    if context not in _contexts(config):
        return None
    stem = path.stem.strip('_')
    if not stem or AUTHORITY_ID_PREFIX_RE.match(stem):
        return None
    token_count = _token_count(stem)
    max_stem_length = _configured_limit(config, 'max_stem_length', DEFAULT_MAX_STEM_LENGTH)
    max_token_count = _configured_limit(config, 'max_token_count', DEFAULT_MAX_TOKEN_COUNT)
    if len(stem) <= max_stem_length and token_count <= max_token_count:
        return None
    return (
        'Module name "{0}" is suffix-heavy ({1} tokens, {2} chars); use a subpackage '
        'namespace, owner slice, or role membrane instead of a flat suffix chain'.format(
            path.stem,
            token_count,
            len(stem),
        )
    )


def _token_count(stem: str) -> int:
    return len([token for token in stem.split('_') if token])
