"""Repository layout specification helpers.

Responsibility: Provide an overridable view of repo layout directory names.
Usage: Call load_repo_layout() or RepoLayout.from_overrides(...).
Boundary: No implicit IO at import time.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.layout.config import load_layout_overrides
from di_effect_tooling.repo.layout.dirnames import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import CACHE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import DATA_DIRNAME
from di_effect_tooling.repo.layout.dirnames import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import HYPOTHESIS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import PYCACHE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import REPORTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import TMP_DIRNAME
from di_effect_tooling.repo.layout.dirnames import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VENV_DIRNAME
from di_effect_tooling.repo.layout.workspace import CONFIG_DIRNAME
from di_effect_tooling.repo.layout.workspace import PLUGINS_DIRNAME

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = {
    'var_dirname': VAR_DIRNAME,
    'cache_dirname': CACHE_DIRNAME,
    'venv_dirname': VENV_DIRNAME,
    'pycache_dirname': PYCACHE_DIRNAME,
    'hypothesis_dirname': HYPOTHESIS_DIRNAME,
    'artifacts_dirname': ARTIFACTS_DIRNAME,
    'benchmarks_dirname': BENCHMARKS_DIRNAME,
    'data_dirname': DATA_DIRNAME,
    'evidence_dirname': EVIDENCE_DIRNAME,
    'reports_dirname': REPORTS_DIRNAME,
    'tmp_dirname': TMP_DIRNAME,
    'tools_state_dirname': TOOLS_STATE_DIRNAME,
    'config_dirname': CONFIG_DIRNAME,
    'plugins_dirname': PLUGINS_DIRNAME,
}
_LAYOUT_KEYS = tuple(_DEFAULTS)

# ============================================================================
# Public API
# ============================================================================


@frozen
class RepoLayout:
    """Configurable repo layout directory names."""

    var_dirname: str = VAR_DIRNAME
    cache_dirname: str = CACHE_DIRNAME
    venv_dirname: str = VENV_DIRNAME
    pycache_dirname: str = PYCACHE_DIRNAME
    hypothesis_dirname: str = HYPOTHESIS_DIRNAME
    artifacts_dirname: str = ARTIFACTS_DIRNAME
    benchmarks_dirname: str = BENCHMARKS_DIRNAME
    data_dirname: str = DATA_DIRNAME
    evidence_dirname: str = EVIDENCE_DIRNAME
    reports_dirname: str = REPORTS_DIRNAME
    tmp_dirname: str = TMP_DIRNAME
    tools_state_dirname: str = TOOLS_STATE_DIRNAME
    config_dirname: str = CONFIG_DIRNAME
    plugins_dirname: str = PLUGINS_DIRNAME

    @classmethod
    def from_overrides(cls, overrides: Optional[Mapping[str, str]] = None) -> 'RepoLayout':
        """Build a layout from optional overrides."""
        merged = dict(_DEFAULTS)
        if overrides:
            _validate_overrides(overrides)
            merged.update(overrides)
        return cls(**merged)

    def to_mapping(self) -> Dict[str, str]:
        """Return the layout mapping."""
        return {key: getattr(self, key) for key in _LAYOUT_KEYS}


def load_repo_layout(
    path: Optional[Path] = None,
    *,
    root: Optional[Path] = None,
) -> RepoLayout:
    """Load repo layout overrides and return a layout object."""
    overrides = load_layout_overrides(path, root=root)
    return RepoLayout.from_overrides(overrides)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_overrides(overrides: Mapping[str, str]) -> None:
    """Validate layout override keys."""
    for key in overrides:
        if key not in _DEFAULTS:
            raise ConfigError('Unknown layout override key', key=key)
