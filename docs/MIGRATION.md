# Migration Guide: From Other DI Frameworks to di-effect

**Smooth transition from Spring, Guice, Dependency Injector, or Injector to di-effect**

______________________________________________________________________

## 🎯 Quick Comparison Table

| Feature                     | Spring (Java)   | Google Guice  | dependency_injector (Py) | di-effect                    |
| --------------------------- | --------------- | ------------- | ------------------------ | ---------------------------- |
| **Type Safety**             | ✅ Strong       | ✅ Strong     | ⚠️ Partial               | ✅ Full (Protocol + Generic) |
| **Async Support**           | ✅ Yes          | ❌ No         | ✅ Yes                   | ✅ AsyncInjector             |
| **Functional Patterns**     | ⚠️ Limited      | ⚠️ Limited    | ❌ No                    | ✅ Effect/Result monads      |
| **Explicit Error Handling** | ❌ Exceptions   | ❌ Exceptions | ❌ Exceptions            | ✅ Result[E,T]               |
| **Lazy Loading**            | ✅ @Lazy        | ✅ Provider   | ✅ Singleton/Provider    | ✅ Lazy[T]                   |
| **Scopes**                  | ✅ Multiple     | ✅ Multiple   | ✅ Multiple              | ✅ SINGLETON/TRANSIENT       |
| **Configuration**           | XML/Annotations | Annotations   | Python                   | Pure Python                  |
| **Learning Curve**          | Steep           | Medium        | Low                      | Low-Medium                   |

______________________________________________________________________

## 🚀 From Spring Framework (Java)

### Concept Mapping

| Spring                | di-effect                     | Notes                      |
| --------------------- | ----------------------------- | -------------------------- |
| `@Autowired`          | `Inject[T]`                   | Type-based injection       |
| `@Component`          | `injector.register(Class)`    | Manual registration        |
| `@Singleton`          | `scope=Scope.SINGLETON`       | Default scope              |
| `@Scope("prototype")` | `scope=Scope.TRANSIENT`       | New instance per injection |
| `@Lazy`               | `Lazy[T]`                     | Deferred initialization    |
| `@Qualifier`          | `Value[str]` or custom marker | Named dependencies         |
| `ApplicationContext`  | `Injector`                    | Container                  |

### Migration Example 1: Basic Service

**Spring (Java)**:

```java
@Component
public class UserService {
    @Autowired
    private DatabaseConnection db;

    public User getUser(int id) {
        return db.query("SELECT * FROM users WHERE id = " + id);
    }
}

// Configuration
@Configuration
public class AppConfig {
    @Bean
    public DatabaseConnection databaseConnection() {
        return new DatabaseConnection("jdbc:mysql://localhost");
    }
}
```

**di-effect (Python)**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

class DatabaseConnection:
    def __init__(self, url: str):
        self.url = url

    def query(self, sql: str):
        # Implementation
        pass

class UserService:
    def __init__(self, db: Inject[DatabaseConnection]):
        self.db = db

    def get_user(self, user_id: int):
        return self.db.query(f"SELECT * FROM users WHERE id = {user_id}")

# Setup
injector = Injector()
injector.register(DatabaseConnection, factory=lambda: DatabaseConnection("jdbc:mysql://localhost"))
injector.register(UserService)

# Usage
service = injector.resolve(UserService)
```

### Migration Example 2: Singleton Scope

**Spring**:

```java
@Component
@Scope("singleton")  // Default
public class ConfigService { }
```

**di-effect**:

```python
from di_effect_core.injector.scope import Scope

injector.register(ConfigService, scope=Scope.SINGLETON)  # Default
```

### Migration Example 3: Prototype Scope

**Spring**:

```java
@Component
@Scope("prototype")
public class RequestHandler { }
```

**di-effect**:

```python
injector.register(RequestHandler, scope=Scope.TRANSIENT)
```

### Migration Example 4: Lazy Initialization

**Spring**:

```java
@Component
public class ServiceA {
    @Lazy
    @Autowired
    private ServiceB serviceB;
}
```

**di-effect**:

```python
from di_effect_core.runtime.lazy import Lazy

class ServiceA:
    def __init__(self, service_b: Inject[Lazy[ServiceB]]):
        self._service_b = service_b

    @property
    def service_b(self):
        return self._service_b.get()
```

______________________________________________________________________

## 🎯 From Google Guice (Java)

### Concept Mapping

| Guice         | di-effect                           | Notes                 |
| ------------- | ----------------------------------- | --------------------- |
| `@Inject`     | `Inject[T]`                         | Constructor injection |
| `Module`      | `Injector.register()` calls         | Binding configuration |
| `Injector`    | `Injector`                          | DI container          |
| `Provider<T>` | `Lazy[T]` or factory                | Deferred creation     |
| `@Singleton`  | `scope=Scope.SINGLETON`             | Singleton scope       |
| `@Named`      | `Value[str]`                        | Named binding         |
| `bind().to()` | `register(interface, factory=impl)` | Interface binding     |

### Migration Example 1: Module Configuration

**Guice**:

```java
public class AppModule extends AbstractModule {
    @Override
    protected void configure() {
        bind(DatabaseInterface.class).to(MySQLDatabase.class);
        bind(CacheInterface.class).to(RedisCache.class);
    }
}

Injector injector = Guice.createInjector(new AppModule());
```

**di-effect**:

```python
from typing import Protocol

class DatabaseInterface(Protocol):
    def query(self, sql: str): ...

class MySQLDatabase:
    def query(self, sql: str):
        # Implementation
        pass

injector = Injector()
injector.register(DatabaseInterface, factory=MySQLDatabase)
injector.register(CacheInterface, factory=RedisCache)
```

### Migration Example 2: Provider Pattern

**Guice**:

```java
@Inject
Provider<ExpensiveResource> resourceProvider;

ExpensiveResource resource = resourceProvider.get();
```

**di-effect**:

```python
class Service:
    def __init__(self, resource: Inject[Lazy[ExpensiveResource]]):
        self._resource = resource

    def use_resource(self):
        resource = self._resource.get()  # Created on first access
        # Use resource
```

______________________________________________________________________

## 🐍 From dependency_injector (Python)

### Concept Mapping

| dependency_injector     | di-effect                 | Notes                 |
| ----------------------- | ------------------------- | --------------------- |
| `Container`             | `Injector`                | DI container          |
| `providers.Singleton()` | `scope=Scope.SINGLETON`   | Singleton provider    |
| `providers.Factory()`   | `scope=Scope.TRANSIENT`   | Factory provider      |
| `Provide[T]`            | `Inject[T]`               | Type marker           |
| `@inject` decorator     | `Inject[T]` in `__init__` | Constructor injection |
| `Container.wire()`      | `injector.resolve()`      | Dependency resolution |

### Migration Example 1: Container to Injector

**dependency_injector**:

```python
from dependency_injector import containers, providers

class Container(containers.DeclarativeContainer):
    config = providers.Configuration()

    database = providers.Singleton(
        DatabaseConnection,
        host=config.db.host,
        port=config.db.port,
    )

    user_service = providers.Factory(
        UserService,
        db=database,
    )

container = Container()
container.config.from_yaml('config.yaml')
service = container.user_service()
```

**di-effect**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.injector.scope import Scope

# Configuration
config = {'db': {'host': 'localhost', 'port': 3306}}

injector = Injector()

# Singleton database
injector.register(
    DatabaseConnection,
    factory=lambda: DatabaseConnection(
        host=config['db']['host'],
        port=config['db']['port']
    ),
    scope=Scope.SINGLETON
)

# Factory user service (TRANSIENT is default)
injector.register(UserService)

service = injector.resolve(UserService)
```

### Migration Example 2: Wiring

**dependency_injector**:

```python
from dependency_injector.wiring import inject, Provide

@inject
def process_user(
    user_id: int,
    service: UserService = Provide[Container.user_service]
):
    return service.get_user(user_id)

container.wire(modules=[__name__])
```

**di-effect**:

```python
# Option 1: Explicit resolution
def process_user(user_id: int):
    service = injector.resolve(UserService)
    return service.get_user(user_id)

# Option 2: Function wrapping with Computation
from di_effect_core.runtime.computation import Computation

def process_user(user_id: int, service: Inject[UserService]):
    return service.get_user(user_id)

computation = Computation.from_function(process_user)
result = computation.run(injector, user_id=123)
```

______________________________________________________________________

## 📦 From injector (Python)

### Concept Mapping

| injector           | di-effect            | Notes                  |
| ------------------ | -------------------- | ---------------------- |
| `Injector`         | `Injector`           | Same name!             |
| `inject` decorator | `Inject[T]` marker   | Constructor annotation |
| `Module`           | Manual `register()`  | Configuration          |
| `singleton` scope  | `Scope.SINGLETON`    | Singleton scope        |
| `@provider`        | `factory=` parameter | Factory function       |

### Migration Example

**injector (Python)**:

```python
from injector import Injector, inject, Module, provider, singleton

class AppModule(Module):
    @singleton
    @provider
    def provide_database(self) -> DatabaseConnection:
        return DatabaseConnection("localhost")

class UserService:
    @inject
    def __init__(self, db: DatabaseConnection):
        self.db = db

injector = Injector([AppModule()])
service = injector.get(UserService)
```

**di-effect**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.injector.scope import Scope
from di_effect_core.markers.injection import Inject

class UserService:
    def __init__(self, db: Inject[DatabaseConnection]):
        self.db = db

injector = Injector()
injector.register(
    DatabaseConnection,
    factory=lambda: DatabaseConnection("localhost"),
    scope=Scope.SINGLETON
)
injector.register(UserService)

service = injector.resolve(UserService)
```

______________________________________________________________________

## 🎯 Key Differences & Advantages

### 1. Type Safety with Protocol

**Other frameworks**:

```python
# Runtime type checking only
injector.register(DatabaseInterface, MySQLDatabase)
```

**di-effect**:

```python
from typing import Protocol

class DatabaseInterface(Protocol):
    def query(self, sql: str) -> list: ...

class MySQLDatabase:
    def query(self, sql: str) -> list:
        # Implementation
        pass

injector.register(DatabaseInterface, factory=MySQLDatabase)
# ✅ Mypy/Pyright will validate protocol compliance
```

### 2. Explicit Error Handling with Result[E,T]

**Other frameworks** (exceptions):

```python
def get_user(user_id: int) -> User:
    if not user_exists(user_id):
        raise UserNotFoundError()  # Hidden error path
    return db.query(...)
```

**di-effect** (Result):

```python
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

def get_user(user_id: int) -> Result[str, User]:
    if not user_exists(user_id):
        return Failure(error="User not found")  # Explicit error
    user = db.query(...)
    return Success(value=user)
```

**Benefits**:

- ✅ Errors visible in type signature
- ✅ Compiler forces error handling
- ✅ No hidden exception paths

### 3. Context-Aware Computation with Effect[R,E,T]

**Unique to di-effect** - combines Reader monad + Result:

```python
from di_effect_core.runtime.effect import Effect

class Config:
    def __init__(self, api_key: str, timeout: int):
        self.api_key = api_key
        self.timeout = timeout

def fetch_data(symbol: str) -> Effect[Config, str, dict]:
    """Computation that depends on Config context."""
    def _fetch(ctx: Config) -> Result[str, dict]:
        # Use ctx.api_key and ctx.timeout
        if not ctx.api_key:
            return Failure(error="API key missing")
        # Fetch data
        return Success(value={"symbol": symbol, "price": 100.5})

    return Effect(_fetch)

# Deferred execution
effect = fetch_data("AAPL")

# Run with different contexts
config1 = Config(api_key="key1", timeout=30)
result1 = effect.run(config1)

config2 = Config(api_key="key2", timeout=60)
result2 = effect.run(config2)
```

**No equivalent in Spring/Guice/dependency_injector**

______________________________________________________________________

## 🔄 Step-by-Step Migration Process

### Step 1: Audit Dependencies (1-2 hours)

Create inventory of:

- [ ] All injectable services
- [ ] Scope requirements (singleton/transient)
- [ ] Factory functions
- [ ] Circular dependencies
- [ ] Async dependencies

### Step 2: Replace Annotations (2-4 hours)

**Before** (Spring):

```java
@Component
@Scope("singleton")
public class MyService {
    @Autowired
    private DatabaseConnection db;
}
```

**After** (di-effect):

```python
from di_effect_core.markers.injection import Inject
from di_effect_core.injector.scope import Scope

class MyService:
    def __init__(self, db: Inject[DatabaseConnection]):
        self.db = db

# Registration
injector.register(MyService, scope=Scope.SINGLETON)
```

### Step 3: Update Configuration (1-2 hours)

Centralize all `injector.register()` calls:

```python
def configure_injector() -> Injector:
    """Application DI configuration."""
    injector = Injector()

    # Infrastructure
    injector.register(DatabaseConnection, factory=create_db_connection, scope=Scope.SINGLETON)
    injector.register(CacheConnection, factory=create_cache, scope=Scope.SINGLETON)

    # Services
    injector.register(UserService)
    injector.register(OrderService)
    injector.register(PaymentService)

    # Repositories
    injector.register(UserRepository)
    injector.register(OrderRepository)

    return injector
```

### Step 4: Handle Circular Dependencies (1-2 hours)

**Before** (Spring handles automatically):

```java
@Component
class A {
    @Autowired B b;
}

@Component
class B {
    @Autowired A a;
}
```

**After** (di-effect with Lazy):

```python
from di_effect_core.runtime.lazy import Lazy

class A:
    def __init__(self, b: Inject[Lazy[B]]):
        self._b = b

    @property
    def b(self):
        return self._b.get()

class B:
    def __init__(self, a: Inject[A]):
        self.a = a

injector.register(A)
injector.register(B)
```

### Step 5: Migrate to Result/Effect (Optional, 4-8 hours)

Replace exception-based error handling:

**Before**:

```python
def process_order(order_id: int) -> Order:
    order = order_repo.find_by_id(order_id)
    if not order:
        raise OrderNotFoundError()

    payment = payment_service.process(order)
    if not payment.success:
        raise PaymentFailedError()

    return order
```

**After**:

```python
def process_order(order_id: int) -> Result[str, Order]:
    return (
        order_repo.find_by_id(order_id)
        .flat_map(lambda order: payment_service.process(order)
        .map(lambda payment: order)
    )
```

### Step 6: Test Migration (2-4 hours)

```python
import pytest
from di_effect_core.injector.core import Injector

def test_user_service_injection():
    """Test DI works correctly."""
    injector = Injector()
    injector.register(MockDatabase, scope=Scope.SINGLETON)
    injector.register(UserService)

    service = injector.resolve(UserService)

    assert isinstance(service.db, MockDatabase)
    assert service.db is injector.resolve(MockDatabase)  # Same instance (SINGLETON)
```

______________________________________________________________________

## 📊 Migration Time Estimates

| Project Size                   | Estimated Time | Complexity |
| ------------------------------ | -------------- | ---------- |
| **Small** (\<10 services)      | 4-8 hours      | Low        |
| **Medium** (10-50 services)    | 2-3 days       | Medium     |
| **Large** (50-200 services)    | 1-2 weeks      | High       |
| **Enterprise** (200+ services) | 2-4 weeks      | Very High  |

______________________________________________________________________

## ✅ Migration Checklist

### Pre-Migration

- [ ] Audit all injectable dependencies
- [ ] Identify circular dependencies
- [ ] Document current scopes (singleton/transient)
- [ ] List all factory methods
- [ ] Review async dependencies

### During Migration

- [ ] Install di-effect packages
- [ ] Create injector configuration module
- [ ] Migrate services one module at a time
- [ ] Update import statements
- [ ] Replace @Autowired/@Inject with Inject[T]
- [ ] Convert Spring scopes to di-effect scopes
- [ ] Handle circular dependencies with Lazy[T]
- [ ] Update tests

### Post-Migration

- [ ] Run all tests
- [ ] Verify no circular dependency errors
- [ ] Check singleton behavior (same instances)
- [ ] Validate async resolution (if using AsyncInjector)
- [ ] Profile performance (should be comparable or faster)
- [ ] Update documentation

______________________________________________________________________

## 🚀 Beyond Migration: di-effect Unique Features

Once migrated, leverage di-effect's unique capabilities:

### 1. Pipeline DSL

```python
from di_effect_data.pipeline.steps import step, pipeline

@step
def extract(source: str) -> list:
    return [1, 2, 3]

@step
def transform(data: list) -> list:
    return [x * 2 for x in data]

spec = pipeline("etl").steps(extract, transform).build()
```

### 2. CDC/PIT for Quantitative Finance

```python
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.zipper import apply_cdc_events

events = normalize_cdc_events(raw_events, pk_cols=["symbol"])
pit_table = apply_cdc_events(current_state, events, pk_cols=["symbol"])
```

### 3. Structured Error Handling

```python
result = (
    parse_input(raw_data)
    .flat_map(validate_schema)
    .flat_map(transform_data)
    .map(save_to_db)
)

if result.is_success():
    print(f"Saved {result.value} records")
else:
    logger.error(f"Pipeline failed: {result.error}")
```

______________________________________________________________________

## 🆘 Migration Support

### Getting Help

1. **Review examples**: `examples/foundations/` for DI patterns
1. **Check notebooks**: `../examples/notebooks/quickstart/01_hello_di.ipynb`
1. **Read Quick Reference**: `examples/QUICK_REFERENCE.md`
1. **Open issue**: Tag with `migration` label

### Common Migration Issues

#### Issue: "Cannot resolve circular dependency"

**Solution**: Use `Lazy[T]` for at least one dependency in the cycle

#### Issue: "Type annotation not recognized"

**Solution**: Ensure using `Inject[T]` from `di_effect_core.markers.injection`

#### Issue: "Service created multiple times (expected singleton)"

**Solution**: Add `scope=Scope.SINGLETON` to `register()`

______________________________________________________________________

## 📚 Additional Resources

- **Examples Index**: `examples/INDEX.md` - All 39 examples categorized
- **Quick Reference**: `examples/QUICK_REFERENCE.md` - Common patterns
- **API Docs**: `docs/api/` - Complete API reference
- **ADRs**: `docs/ssot/adrs/` - Architecture decisions

**Last Updated**: 2026-02-21
**Supports Migration From**: Spring, Guice, dependency_injector, injector
**Average Migration Time**: 4 hours (small) to 4 weeks (enterprise)
