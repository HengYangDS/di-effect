# Quick Start Example - di-effect

**Time**: 5 minutes
**Prerequisites**: Python 3.6+, di-effect-core installed

This example demonstrates the core concepts of di-effect in a simple,
runnable project.

---

## Installation

```bash
# Install di-effect-core
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core

# Or from local clone
cd di-effect
pip install -e packages/di-effect-core
```

---

## Files

- `01_basic_di.py` - Basic dependency injection
- `02_scoped_services.py` - Scoped services (singleton, transient)
- `03_result_handling.py` - Result type for error handling
- `04_effect_composition.py` - Effect composition and chaining
- `05_real_world_example.py` - Realistic application example

---

## Run Examples

```bash
cd examples/quickstart

# Run all examples
python 01_basic_di.py
python 02_scoped_services.py
python 03_result_handling.py
python 04_effect_composition.py
python 05_real_world_example.py
```

---

## Example 1: Basic Dependency Injection

See [01_basic_di.py](01_basic_di.py) for full code.

```python
from di_effect_core import Injector
from di_effect_core.markers import Inject

# Define services
class Database:
    def query(self, sql: str) -> str:
        return f"Result: {sql}"

class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db

# Setup DI
injector = Injector()
injector.register(Database)
injector.register(UserService)

# Use
user_service = injector.resolve(UserService)
print(user_service.get_user(1))
```

**Key Concepts**:
- `Inject[T]` marker for dependency injection
- `Injector.register()` for service registration
- `Injector.resolve()` for service retrieval

---

## Example 2: Scoped Services

See [02_scoped_services.py](02_scoped_services.py) for full code.

**Singleton** (shared instance):
```python
from di_effect_core.scope import Scope

injector.register(Database, scope=Scope.SINGLETON)
```

**Transient** (new instance each time):
```python
injector.register(Logger, scope=Scope.TRANSIENT)
```

---

## Example 3: Result Type

See [03_result_handling.py](03_result_handling.py) for full code.

```python
from di_effect_core import Result, Ok, Err

def divide(a: int, b: int) -> Result[str, float]:
    if b == 0:
        return Err("Division by zero")
    return Ok(a / b)

# Check result
result = divide(10, 2)
if result.is_ok():
    print(f"Success: {result.unwrap()}")
else:
    print(f"Error: {result.unwrap_err()}")
```

**Key Concepts**:
- `Result[E, T]` for explicit error handling
- `Ok(value)` for success
- `Err(error)` for failure
- `.is_ok()` / `.is_err()` for checking
- `.unwrap()` / `.unwrap_err()` for extracting values

---

## Example 4: Effect Composition

See [04_effect_composition.py](04_effect_composition.py) for full code.

```python
from di_effect_core import Result

# Functional composition with map and flat_map
result = (
    db.find_user(user_id)
    .map(lambda user: user['email'])
    .flat_map(lambda email: email_service.send_email(email, 'Welcome!', 'Hello!'))
)
```

**Key Concepts**:
- `.map()` transforms success values
- `.flat_map()` chains operations that return Results
- Errors propagate automatically through the chain
- Reduces boilerplate error checking
- Integrates seamlessly with DI

---

## Example 5: Real-World Application

See [05_real_world_example.py](05_real_world_example.py) for full code.

Complete order processing system demonstrating:

```python
class OrderService:
    def __init__(
        self,
        product_repo: Inject[ProductRepository],
        order_repo: Inject[OrderRepository],
        pricing: Inject[PricingService],
        validation: Inject[OrderValidationService],
    ):
        self.product_repo = product_repo
        self.order_repo = order_repo
        self.pricing = pricing
        self.validation = validation
```

**Key Concepts**:
- Multi-service composition with DI
- SINGLETON for shared config
- TRANSIENT for stateful repositories
- Business validation with Result types
- Clean separation of concerns (data, validation, pricing)

---

## Next Steps

1. **Read Documentation**: [docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md)
2. **Explore Examples**: [examples/](../) directory
3. **Try Extensions**: Install di-effect-data, di-effect-web, etc.
4. **Build Your App**: Start with this template

---

## Common Patterns

### Repository Pattern
```python
class UserRepository:
    def __init__(self, db: Inject[Database]):
        self.db = db

    def find_by_id(self, user_id: int) -> Result[str, dict]:
        # Implementation
        pass
```

### Service Layer
```python
class UserService:
    def __init__(self, repo: Inject[UserRepository]):
        self.repo = repo

    def get_user_profile(self, user_id: int) -> Result[str, dict]:
        # Business logic
        pass
```

### Controller/Handler
```python
class UserController:
    def __init__(self, service: Inject[UserService]):
        self.service = service

    def handle_get_user(self, request):
        user_id = request.params['id']
        return self.service.get_user_profile(user_id)
```

---

## Troubleshooting

**Import Error**: Ensure di-effect-core is installed
```bash
pip list | grep di-effect
```

**Injection Error**: Check `Inject[T]` markers are used
```python
# ❌ Wrong
def __init__(self, db: Database):

# ✅ Correct
def __init__(self, db: Inject[Database]):
```

**Registration Error**: Ensure services are registered
```python
injector.register(Database)
injector.register(UserService)
```

---

## Resources

- [Installation Guide](../../INSTALL.md)
- [Quick Start](../../docs/QUICKSTART.md)
- [Architecture Overview](../../docs/ARCHITECTURE.md)
- [Migration Guide](../../docs/ssot/guides/usage/02_MIGRATION_GUIDE.md)
- [API Reference](../../docs/ssot/core/)
