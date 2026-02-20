# 01-basics: Core Dependency Injection Concepts

Learn the fundamentals of di-effect's dependency injection system.

## Prerequisites

```bash
pip install -e packages/di-effect-core
```

## Examples

### 01. Simple DI
**File**: `01_simple_di.py`
**Run**: `python -m examples.01-basics.01_simple_di`

Learn the absolute basics:
- Creating an Injector
- Manual service registration
- Resolving dependencies

### 02. Inject Markers
**File**: `02_inject_markers.py`
**Run**: `python -m examples.01-basics.02_inject_markers`

Automatic dependency wiring:
- Using `Inject[T]` markers
- Automatic dependency resolution
- Recursive dependency chains

### 03. SINGLETON Scope
**File**: `03_scopes_singleton.py`
**Run**: `python -m examples.01-basics.03_scopes_singleton`

Shared instance pattern:
- One instance across the application
- Perfect for config, connection pools, caches
- Resource efficiency

### 04. TRANSIENT Scope
**File**: `04_scopes_transient.py`
**Run**: `python -m examples.01-basics.04_scopes_transient`

Per-resolution instances:
- New instance for each resolution
- Default scope
- Perfect for request handlers, per-operation state

## Learning Path

1. Start with **01_simple_di.py** to understand manual DI
2. Move to **02_inject_markers.py** to see automatic wiring
3. Learn **03_scopes_singleton.py** for shared resources
4. Understand **04_scopes_transient.py** for per-request state

## Key Concepts

### Injector
The container that manages service creation and lifetime.

### Inject[T]
Type marker for automatic dependency injection.

### Scopes
- **SINGLETON**: One shared instance
- **TRANSIENT**: New instance per resolution (default)

## Next Steps

After completing these examples, move to:
- **02-patterns**: Learn Result types, async patterns, and advanced DI patterns
- **03-real-world**: See complete application examples
