"""Public-import policy payload loading."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    PUBLIC_IMPORT_CONTRACTS_POLICY_ENV,
)
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Public API
# ============================================================================


def load_policy_payload() -> Dict[str, object]:
    """Load the tracked public import contracts policy payload."""
    return load_toml_policy_strict(
        env_key=PUBLIC_IMPORT_CONTRACTS_POLICY_ENV,
        default_rel=PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
    )
