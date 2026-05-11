"""Contract-plan adoption guard for policy surfaces."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_ROOT = repository_root()
_SURFACE_ROOT = (
    _REPO_ROOT
    / 'packages'
    / 'di-effect-tooling'
    / 'src'
    / 'di_effect_tooling'
    / 'repo'
    / 'policy'
    / 'checks'
    / 'surfaces'
)
_FORBIDDEN_SURFACE_FLOW_TOKENS = (
    'load_toml_payload',
    'load_toml_payloads',
    'loaded_payload_mapping',
    'collect_mapping_suite_issues',
    'load_text_payload',
    'load_text_payloads',
    'loaded_text_payload_mapping',
    'collect_text_suite_issues',
)

# ============================================================================
# Tests
# ============================================================================


def test_policy_surfaces_use_contract_plans_for_file_backed_contracts() -> None:
    issues: List[str] = []
    for path in sorted(_SURFACE_ROOT.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        text = path.read_text(encoding='utf-8')
        for token in _FORBIDDEN_SURFACE_FLOW_TOKENS:
            if token not in text:
                continue
            rel_path = path.relative_to(_REPO_ROOT).as_posix()
            issues.append(f'{rel_path}: use contracts.plans.toml_mapping instead of direct {token}')
    assert issues == []
