# 11.22 Spec Overlay + Validate + Compile

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-SPEC-OVERLAY-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18 and §9.20

```python
from typing import List, Tuple
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = "v1"


SPEC_ERR_DUPLICATE = "duplicate_provider"
SPEC_ERR_OVERRIDE = "override_without_base"
SPEC_ERR_MISSING = "missing_provider"
SPEC_ERR_NON_CALLABLE = "non_callable_provider"
SPEC_ERR_INVALID_SCOPE = "invalid_scope"
SPEC_ERR_INVALID_VERSION = "invalid_version"


@frozen
class SpecIssue:
    code: str
    message: str


def _key_id(key: object) -> str:
    canonical = getattr(key, "canonical", None)
    if canonical:
        return str(canonical)
    if isinstance(key, str):
        return key
    if isinstance(key, type):
        return f"{key.__module__}.{key.__qualname__}"
    return repr(key)


def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else "v1"
    return SystemSpec(providers=providers, version=version)


def validate_spec(
    spec: SystemSpec, required: List[object]
) -> Tuple[bool, List[SpecIssue]]:
    seen = {}
    errors: List[SpecIssue] = []
    allowed_scopes = {Scope.SINGLETON, Scope.REQUEST, Scope.SESSION, Scope.TRANSIENT}

    if not isinstance(spec.version, str) or not spec.version:
        errors.append(SpecIssue(SPEC_ERR_INVALID_VERSION, "spec.version"))

    for idx, item in enumerate(spec.providers):
        key_id = _key_id(item.key)
        if key_id in seen and not item.override:
            errors.append(SpecIssue(SPEC_ERR_DUPLICATE, f"{key_id} at {idx}"))
        if key_id not in seen and item.override:
            errors.append(SpecIssue(SPEC_ERR_OVERRIDE, f"{key_id} at {idx}"))
        if not callable(item.provider):
            errors.append(SpecIssue(SPEC_ERR_NON_CALLABLE, f"{key_id} at {idx}"))
        if item.scope not in allowed_scopes:
            errors.append(SpecIssue(SPEC_ERR_INVALID_SCOPE, f"{key_id}:{item.scope}"))
        seen[key_id] = idx

    for req in required:
        req_id = _key_id(req)
        if req_id not in seen:
            errors.append(SpecIssue(SPEC_ERR_MISSING, req_id))

    return (len(errors) == 0, errors)


def compile_spec(spec: SystemSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    return injector


base = SystemSpec(providers=[ProviderSpec("db", lambda: "prod")])
env = SystemSpec(providers=[ProviderSpec("db", lambda: "staging", override=True)])
test = SystemSpec(providers=[ProviderSpec("db", lambda: "test", override=True)])

final_spec = merge_in_order([base, env, test])  # base -> env -> test
is_valid, issues = validate_spec(final_spec, required=["db"])
if not is_valid:
    raise RuntimeError("; ".join(f"{issue.code}:{issue.message}" for issue in issues))
injector = compile_spec(final_spec)
```
