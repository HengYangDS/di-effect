"""Package metadata and architectural overview for di-effect-core."""

from typing import Dict
from typing import List
from typing import Tuple

from typing_extensions import Final

__version__: Final[str] = '0.3.0'
__project_name__: Final[str] = 'di_effect_core'

CORE_FOUNDATION: Final[Tuple[str, ...]] = (
    'diagnostics',
    'keys',
    'types',
    'markers',
    'normalize',
    'validation',
)

CORE_RUNTIME: Final[Tuple[str, ...]] = (
    'exceptions',
    'result',
    'serde',
    'effect',
    'computation',
    'graph',
    'registry',
    'global_cache',
    'scope',
    'compiler',
    'spec_plan',
    'policy',
    'events',
    'injector',
    'thread_safe_injector',
    'async_injector',
    'lazy',
    'optional',
    'hooks',
    'di',
)

MODULE_IMPORT_ORDER: Final[Tuple[str, ...]] = (
    *CORE_FOUNDATION,
    *CORE_RUNTIME,
)

PUBLIC_APIS: Final[Dict[str, List[str]]] = {
    'diagnostics': [
        'DiagnosticsReport',
    ],
    'exceptions': [
        'Error',
        'DependencyNotFoundError',
        'DependencyCycleError',
        'InvalidScopeError',
        'ContractError',
        'InjectionError',
        'ConfigError',
    ],
    'result.core': [
        'Result',
        'Success',
        'Failure',
        'UnwrapError',
    ],
    'effect': [
        'Effect',
    ],
    'computation': [
        'Computation',
    ],
    'registry': [
        'Scope',
        'Registration',
        'Registry',
        'RegistryBuilder',
    ],
    'global_cache': [
        'GlobalCache',
        'get_global_cache',
        'clear_global_cache',
    ],
    'scope': [
        'ScopeContext',
        'ScopeManager',
    ],
    'injector.config': [
        'DIConfig',
        'ResolutionMetrics',
    ],
    'injector.core': [
        'Injector',
    ],
    'thread_safe_injector': [
        'ThreadSafeInjector',
    ],
    'async_injector': [
        'AsyncInjector',
    ],
    'lazy': [
        'Lazy',
        'make_lazy',
    ],
    'validation': [
        'ValidationIssue',
        'ValidationReport',
        'issue',
        'report',
        'validate',
        'validate_all',
    ],
    'policy': [
        'PolicyContext',
        'PolicyEngine',
        'PolicyRule',
        'policy_rule',
    ],
    'spec_plan': [
        'SpecCompiler',
        'PlanRunner',
        'compile_spec',
        'run_plan',
    ],
    'events': [
        'EventEnvelope',
        'EVENT_SCHEMA_VERSION',
        'SEVERITY_ERROR',
        'SEVERITY_INFO',
        'SEVERITY_WARNING',
        'build_event',
        'event_context',
        'event_context_map',
        'current_event_context',
        'new_scope_id',
    ],
    'keys': [
        'Path',
        'TypeKey',
        'NameKey',
        'DepKey',
        'ensure_dep_key',
        'normalize_path',
        'name_key_from_path',
        'key_kind',
        'key_canonical',
        'key_display',
        'key_id',
        'key_metadata',
    ],
    'markers': [
        'Inject',
        'Param',
        'Value',
        'ConfigKey',
    ],
    'hooks': [
        'hookspec',
        'hookimpl',
        'HookSpecs',
        'HookManager',
        'get_global_hooks',
    ],
    'optional': [
        'optional',
    ],
    'di': [
        'di',
    ],
}
