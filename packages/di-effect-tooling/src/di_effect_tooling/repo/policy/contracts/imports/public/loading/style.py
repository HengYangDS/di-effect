"""Public-import style policy state."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_tooling.repo.policy.contracts.imports.public.loading.payload import (
    load_policy_payload,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    IMPORT_STYLE_ATTRIBUTE_NAMES,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    IMPORT_STYLE_STRING_TUPLE_BINDINGS,
)
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    PUBLIC_IMPORT_STYLE_CHECK_TITLE: str
    PUBLIC_IMPORT_STYLE_CHECK_HINT: str
    PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM: str
    PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM: str
    PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES: tuple[str, ...]
    PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES: tuple[str, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _build_import_style_check_hint(
    *,
    symbol_import_form: str,
    module_import_form: str,
    forbidden_absolute_projection_examples: tuple[str, ...],
    allowed_relative_projection_examples: tuple[str, ...],
) -> str:
    if not forbidden_absolute_projection_examples:
        raise ValueError(
            'import_style.forbidden_absolute_module_projection_examples must be non-empty'
        )
    hint = (
        f'use `{symbol_import_form}` only for symbols; bind module namespaces with `{module_import_form}`; '
        f'do not use absolute projection forms such as `{forbidden_absolute_projection_examples[0]}`'
    )
    if not allowed_relative_projection_examples:
        return hint
    return f'{hint}; relative same-package forms such as `{allowed_relative_projection_examples[0]}` remain allowed'


def _load_style_contract_state() -> dict[str, object]:
    return _resolve_style_contract_state(load_policy_payload())


def _resolve_style_contract_state(payload: dict[str, object]) -> dict[str, object]:
    state: dict[str, object] = {}
    import_style = mapping_or_empty(payload.get('import_style'))
    bind_string_tuple_fields(
        state,
        import_style,
        section='import_style',
        bindings=IMPORT_STYLE_STRING_TUPLE_BINDINGS,
    )
    state['PUBLIC_IMPORT_STYLE_CHECK_TITLE'] = require_string(
        import_style.get('check_title'),
        field='import_style.check_title',
    )
    state['PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM'] = require_string(
        import_style.get('symbol_import_form'),
        field='import_style.symbol_import_form',
    )
    state['PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM'] = require_string(
        import_style.get('module_import_form'),
        field='import_style.module_import_form',
    )
    state['PUBLIC_IMPORT_STYLE_CHECK_HINT'] = _build_import_style_check_hint(
        symbol_import_form=str(state['PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM']),
        module_import_form=str(state['PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM']),
        forbidden_absolute_projection_examples=_state_string_tuple(
            state,
            'PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES',
        ),
        allowed_relative_projection_examples=_state_string_tuple(
            state,
            'PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES',
        ),
    )
    return state


def _state_string_tuple(state: dict[str, object], key: str) -> tuple[str, ...]:
    value = state.get(key, ())
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(item) for item in value)


# ============================================================================
# Module State
# ============================================================================

_STYLE_CONTRACT_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=IMPORT_STYLE_ATTRIBUTE_NAMES,
    values_loader=_load_style_contract_state,
)
