"""Public-import contract policy settings."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_IMPORT_CONTRACTS_POLICY_ENV = 'DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH'
PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/public_import_contracts.toml'
)
SCAN_PATH_TUPLE_BINDINGS = (('PUBLIC_IMPORT_CONTRACTS_TARGETS', 'targets'),)
SCAN_STRING_TUPLE_BINDINGS = (
    ('PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES', 'code_fence_languages'),
    ('PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS', 'allow_context_tokens'),
)
IMPORT_STYLE_STRING_TUPLE_BINDINGS = (
    (
        'PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES',
        'forbidden_absolute_module_projection_examples',
    ),
    (
        'PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES',
        'allowed_relative_module_projection_examples',
    ),
)
SCAN_CONTRACT_ATTRIBUTE_NAMES = (
    'PUBLIC_IMPORT_CONTRACTS_TARGETS',
    'PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES',
    'PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS',
    'PUBLIC_IMPORT_CONTRACTS_CONTRACTS',
    'PUBLIC_IMPORT_MODULE_CONTRACTS',
)
IMPORT_STYLE_ATTRIBUTE_NAMES = (
    'PUBLIC_IMPORT_STYLE_CHECK_TITLE',
    'PUBLIC_IMPORT_STYLE_CHECK_HINT',
    'PUBLIC_IMPORT_STYLE_SYMBOL_IMPORT_FORM',
    'PUBLIC_IMPORT_STYLE_MODULE_IMPORT_FORM',
    'PUBLIC_IMPORT_STYLE_FORBID_ABSOLUTE_MODULE_PROJECTION_EXAMPLES',
    'PUBLIC_IMPORT_STYLE_ALLOWED_RELATIVE_MODULE_PROJECTION_EXAMPLES',
)
