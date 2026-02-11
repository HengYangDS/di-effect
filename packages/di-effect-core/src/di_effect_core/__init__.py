"""di-effect-core: core runtime and shared primitives."""

from di_effect_core.async_injector import AsyncInjector
from di_effect_core.computation import Computation
from di_effect_core.di import di
from di_effect_core.diagnostics import DiagnosticsReport
from di_effect_core.effect import Effect
from di_effect_core.events import EVENT_SCHEMA_VERSION
from di_effect_core.events import SEVERITY_ERROR
from di_effect_core.events import SEVERITY_INFO
from di_effect_core.events import SEVERITY_WARNING
from di_effect_core.events import EventEnvelope
from di_effect_core.events import build_event
from di_effect_core.events import current_event_context
from di_effect_core.events import event_context
from di_effect_core.events import event_context_map
from di_effect_core.events import new_scope_id
from di_effect_core.exceptions import ConfigError
from di_effect_core.exceptions import ContractError
from di_effect_core.exceptions import DependencyCycleError
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.exceptions import Error
from di_effect_core.exceptions import InjectionError
from di_effect_core.exceptions import InvalidScopeError
from di_effect_core.global_cache import GlobalCache
from di_effect_core.global_cache import clear_global_cache
from di_effect_core.global_cache import get_global_cache
from di_effect_core.hooks import HookManager
from di_effect_core.hooks import HookSpecs
from di_effect_core.hooks import get_global_hooks
from di_effect_core.hooks import hookimpl
from di_effect_core.hooks import hookspec
from di_effect_core.injector import DIConfig
from di_effect_core.injector import Injector
from di_effect_core.injector import ResolutionMetrics
from di_effect_core.keys import DepKey
from di_effect_core.keys import NameKey
from di_effect_core.keys import Path
from di_effect_core.keys import TypeKey
from di_effect_core.keys import ensure_dep_key
from di_effect_core.keys import key_canonical
from di_effect_core.keys import key_display
from di_effect_core.keys import key_id
from di_effect_core.keys import key_kind
from di_effect_core.keys import key_metadata
from di_effect_core.keys import name_key_from_path
from di_effect_core.keys import normalize_path
from di_effect_core.lazy import Lazy
from di_effect_core.lazy import make_lazy
from di_effect_core.markers import ConfigKey
from di_effect_core.markers import Inject
from di_effect_core.markers import Param
from di_effect_core.markers import Value
from di_effect_core.optional import optional
from di_effect_core.policy import PolicyContext
from di_effect_core.policy import PolicyEngine
from di_effect_core.policy import PolicyRule
from di_effect_core.policy import policy_rule
from di_effect_core.registry import Registration
from di_effect_core.registry import Registry
from di_effect_core.registry import RegistryBuilder
from di_effect_core.registry import Scope
from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
from di_effect_core.result.core import UnwrapError
from di_effect_core.scope import ScopeContext
from di_effect_core.scope import ScopeManager
from di_effect_core.spec_plan import PlanRunner
from di_effect_core.spec_plan import SpecCompiler
from di_effect_core.spec_plan import compile_spec
from di_effect_core.spec_plan import run_plan
from di_effect_core.thread_safe_injector import ThreadSafeInjector
from di_effect_core.validation import ValidationIssue
from di_effect_core.validation import ValidationReport
from di_effect_core.validation import issue
from di_effect_core.validation import report
from di_effect_core.validation import validate
from di_effect_core.validation import validate_all

__all__ = [
    'Error',
    'DependencyNotFoundError',
    'DependencyCycleError',
    'InvalidScopeError',
    'ContractError',
    'InjectionError',
    'ConfigError',
    'DiagnosticsReport',
    'Result',
    'Success',
    'Failure',
    'UnwrapError',
    'Effect',
    'Computation',
    'Scope',
    'Registration',
    'Registry',
    'RegistryBuilder',
    'GlobalCache',
    'get_global_cache',
    'clear_global_cache',
    'ScopeContext',
    'ScopeManager',
    'DIConfig',
    'ResolutionMetrics',
    'Injector',
    'ThreadSafeInjector',
    'AsyncInjector',
    'Lazy',
    'make_lazy',
    'ValidationIssue',
    'ValidationReport',
    'issue',
    'report',
    'validate',
    'validate_all',
    'PolicyContext',
    'PolicyEngine',
    'PolicyRule',
    'policy_rule',
    'SpecCompiler',
    'PlanRunner',
    'compile_spec',
    'run_plan',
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
    'Inject',
    'Param',
    'Value',
    'ConfigKey',
    'hookspec',
    'hookimpl',
    'HookSpecs',
    'HookManager',
    'get_global_hooks',
    'optional',
    'di',
]
