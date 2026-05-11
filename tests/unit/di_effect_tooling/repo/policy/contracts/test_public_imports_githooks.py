"""Tests for `.githooks` public import contract policy coverage."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_contracts_policy
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS

# ============================================================================
# Tests
# ============================================================================


def test_defaults_include_githook_targets() -> None:
    targets = set(public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_TARGETS)

    assert set(GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS).issubset(targets)
    assert '.githooks/**/*.py' in public_import_contracts_policy.PUBLIC_IMPORT_CONTRACTS_TARGETS
