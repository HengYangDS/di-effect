"""Public-import scan and contract policy state."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.policy.contracts.imports.public.loading.model import (
    PublicImportContract,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.model import (
    PublicImportModuleContract,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.payload import (
    load_policy_payload,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    SCAN_CONTRACT_ATTRIBUTE_NAMES,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    SCAN_PATH_TUPLE_BINDINGS,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    SCAN_STRING_TUPLE_BINDINGS,
)
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    PUBLIC_IMPORT_CONTRACTS_TARGETS: tuple[str, ...]
    PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES: tuple[str, ...]
    PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS: tuple[str, ...]
    PUBLIC_IMPORT_CONTRACTS_CONTRACTS: tuple[PublicImportContract, ...]
    PUBLIC_IMPORT_MODULE_CONTRACTS: tuple[PublicImportModuleContract, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _as_contracts(raw: object) -> tuple[PublicImportContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    contracts: list[PublicImportContract] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = cast('dict[str, object]', item)
        symbol = require_string(item_mapping.get('symbol'), field='contract.symbol')
        canonical_import = require_string(
            item_mapping.get('canonical_import'),
            field='contract.canonical_import',
        )
        forbidden_from = require_string_tuple(
            item_mapping.get('forbidden_from', []),
            field='contract.forbidden_from',
        )
        if not forbidden_from:
            raise ValueError(f'Contract `{symbol}` requires forbidden_from entries')
        contracts.append(
            PublicImportContract(
                symbol=symbol,
                canonical_import=canonical_import,
                forbidden_from=forbidden_from,
            )
        )
    return tuple(contracts)


def _as_module_contracts(raw: object) -> tuple[PublicImportModuleContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    contracts: list[PublicImportModuleContract] = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = cast('dict[str, object]', item)
        module = require_string(item_mapping.get('module'), field='module_contract.module')
        if module in seen:
            raise ValueError(f'Duplicate module import contract: {module}')
        seen.add(module)
        contracts.append(PublicImportModuleContract(module=module))
    return tuple(contracts)


def _load_scan_contract_state() -> dict[str, object]:
    return _resolve_scan_contract_state(load_policy_payload())


def _resolve_scan_contract_state(payload: dict[str, object]) -> dict[str, object]:
    state: dict[str, object] = {}
    scan = mapping_or_empty(payload.get('scan'))
    bind_path_tuple_fields(
        state,
        scan,
        section='scan',
        bindings=SCAN_PATH_TUPLE_BINDINGS,
    )
    bind_string_tuple_fields(
        state,
        scan,
        section='scan',
        bindings=SCAN_STRING_TUPLE_BINDINGS,
    )
    state['PUBLIC_IMPORT_CONTRACTS_CONTRACTS'] = _as_contracts(payload.get('contract', []))
    state['PUBLIC_IMPORT_MODULE_CONTRACTS'] = _as_module_contracts(
        payload.get('module_contract', [])
    )
    return state


# ============================================================================
# Module State
# ============================================================================

_SCAN_CONTRACT_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=SCAN_CONTRACT_ATTRIBUTE_NAMES,
    values_loader=_load_scan_contract_state,
)
