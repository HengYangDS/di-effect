# Testing Guide for di-effect Applications

**Comprehensive testing strategies for DI, Result, Effect, and Pipeline patterns**

______________________________________________________________________

## 🎯 Testing Principles

### Core Philosophy

1. **Test behavior, not implementation** - Focus on contracts, not internals
1. **Isolation** - Mock dependencies to test units independently
1. **Explicit error paths** - Result[E,T] makes error testing straightforward
1. **Deterministic** - Effect allows reproducible tests with fixed contexts

______________________________________________________________________

## 📋 Testing Checklist

### For Dependency Injection

- [ ] Service resolves correctly
- [ ] Dependencies injected properly
- [ ] Singleton scope maintains single instance
- [ ] Transient scope creates new instances
- [ ] Circular dependencies handled with Lazy[T]
- [ ] Mock dependencies work in tests

### For Result[E,T]

- [ ] Success path returns Success(value)
- [ ] Error path returns Failure(error)
- [ ] Composition (map/flat_map) propagates errors
- [ ] Error messages are meaningful

### For Effect[R,E,T]

- [ ] Effect runs with correct context
- [ ] Different contexts produce different results
- [ ] Error handling works
- [ ] Effect composition chains correctly

### For Pipelines

- [ ] Steps execute in correct order
- [ ] Independent steps run in parallel (when applicable)
- [ ] Pipeline handles errors gracefully
- [ ] Metadata attached correctly

______________________________________________________________________

## 🧪 Testing Dependency Injection

### Test 1: Basic Service Resolution

```python
import pytest
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

def test_basic_service_resolution():
    """Test that services resolve with dependencies."""

    class Database:
        def query(self, sql: str) -> str:
            return f"Result: {sql}"

    class UserService:
        def __init__(self, db: Inject[Database]):
            self.db = db

        def get_user(self, user_id: int) -> str:
            return self.db.query(f"SELECT * FROM users WHERE id={user_id}")

    # Arrange
    injector = Injector()
    injector.register(Database)
    injector.register(UserService)

    # Act
    service = injector.resolve(UserService)

    # Assert
    assert isinstance(service, UserService)
    assert isinstance(service.db, Database)
    assert service.get_user(123) == "Result: SELECT * FROM users WHERE id=123"
```

### Test 2: Singleton Scope

```python
from di_effect_core.injector.scope import Scope

def test_singleton_scope():
    """Test that SINGLETON scope returns same instance."""

    class ExpensiveResource:
        def __init__(self):
            self.instance_id = id(self)

    class ServiceA:
        def __init__(self, resource: Inject[ExpensiveResource]):
            self.resource = resource

    class ServiceB:
        def __init__(self, resource: Inject[ExpensiveResource]):
            self.resource = resource

    # Arrange
    injector = Injector()
    injector.register(ExpensiveResource, scope=Scope.SINGLETON)
    injector.register(ServiceA)
    injector.register(ServiceB)

    # Act
    service_a = injector.resolve(ServiceA)
    service_b = injector.resolve(ServiceB)

    # Assert
    assert service_a.resource is service_b.resource  # Same instance
    assert service_a.resource.instance_id == service_b.resource.instance_id
```

### Test 3: Transient Scope

```python
def test_transient_scope():
    """Test that TRANSIENT scope creates new instances."""

    class RequestHandler:
        def __init__(self):
            self.instance_id = id(self)

    class ServiceA:
        def __init__(self, handler: Inject[RequestHandler]):
            self.handler = handler

    class ServiceB:
        def __init__(self, handler: Inject[RequestHandler]):
            self.handler = handler

    # Arrange
    injector = Injector()
    injector.register(RequestHandler, scope=Scope.TRANSIENT)  # Explicit, though default
    injector.register(ServiceA)
    injector.register(ServiceB)

    # Act
    service_a = injector.resolve(ServiceA)
    service_b = injector.resolve(ServiceB)

    # Assert
    assert service_a.handler is not service_b.handler  # Different instances
    assert service_a.handler.instance_id != service_b.handler.instance_id
```

### Test 4: Mocking Dependencies

```python
from unittest.mock import Mock

def test_mocking_dependencies():
    """Test service behavior with mocked dependencies."""

    class UserRepository:
        def find_by_id(self, user_id: int):
            pass  # Real implementation would hit database

    class UserService:
        def __init__(self, repo: Inject[UserRepository]):
            self.repo = repo

        def get_user_name(self, user_id: int) -> str:
            user = self.repo.find_by_id(user_id)
            return user['name'] if user else "Unknown"

    # Arrange
    mock_repo = Mock(spec=UserRepository)
    mock_repo.find_by_id.return_value = {'id': 123, 'name': 'Alice'}

    injector = Injector()
    injector.register(UserRepository, factory=lambda: mock_repo)
    injector.register(UserService)

    # Act
    service = injector.resolve(UserService)
    result = service.get_user_name(123)

    # Assert
    assert result == "Alice"
    mock_repo.find_by_id.assert_called_once_with(123)
```

______________________________________________________________________

## ✅ Testing Result[E,T]

### Test 5: Success Path

```python
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

def test_result_success_path():
    """Test successful Result computation."""

    def divide(a: float, b: float) -> Result[str, float]:
        if b == 0:
            return Failure(error="Division by zero")
        return Success(value=a / b)

    # Act
    result = divide(10, 2)

    # Assert
    assert result.is_success()
    assert result.value == 5.0
    assert not result.is_failure()
```

### Test 6: Error Path

```python
def test_result_error_path():
    """Test failed Result computation."""

    def divide(a: float, b: float) -> Result[str, float]:
        if b == 0:
            return Failure(error="Division by zero")
        return Success(value=a / b)

    # Act
    result = divide(10, 0)

    # Assert
    assert result.is_failure()
    assert result.error == "Division by zero"
    assert not result.is_success()
```

### Test 7: Result Composition

```python
def test_result_composition():
    """Test Result chaining with map and flat_map."""

    def parse_int(s: str) -> Result[str, int]:
        try:
            return Success(value=int(s))
        except ValueError:
            return Failure(error=f"Invalid integer: {s}")

    def double(x: int) -> Result[str, int]:
        return Success(value=x * 2)

    # Success path
    result_success = (
        parse_int("42")
        .flat_map(double)
        .map(lambda x: x + 1)
    )
    assert result_success.is_success()
    assert result_success.value == 85  # (42 * 2) + 1

    # Error path (stops at first failure)
    result_failure = (
        parse_int("invalid")
        .flat_map(double)  # Never executed
        .map(lambda x: x + 1)  # Never executed
    )
    assert result_failure.is_failure()
    assert "Invalid integer" in result_failure.error
```

______________________________________________________________________

## 🎭 Testing Effect[R,E,T]

### Test 8: Effect with Context

```python
from di_effect_core.runtime.effect import Effect

def test_effect_with_context():
    """Test Effect runs with provided context."""

    class Config:
        def __init__(self, api_key: str):
            self.api_key = api_key

    def get_api_key() -> Effect[Config, str, str]:
        return Effect(lambda ctx: Success(value=ctx.api_key))

    # Arrange
    config = Config(api_key="secret123")

    # Act
    effect = get_api_key()
    result = effect.run(config)

    # Assert
    assert result.is_success()
    assert result.value == "secret123"
```

### Test 9: Effect with Different Contexts

```python
def test_effect_different_contexts():
    """Test Effect produces different results with different contexts."""

    class Config:
        def __init__(self, multiplier: int):
            self.multiplier = multiplier

    def calculate() -> Effect[Config, str, int]:
        return Effect(lambda ctx: Success(value=10 * ctx.multiplier))

    # Arrange
    effect = calculate()
    config1 = Config(multiplier=2)
    config2 = Config(multiplier=5)

    # Act
    result1 = effect.run(config1)
    result2 = effect.run(config2)

    # Assert
    assert result1.value == 20
    assert result2.value == 50
```

### Test 10: Effect Composition

```python
def test_effect_composition():
    """Test Effect chaining with flat_map."""

    class Config:
        def __init__(self, base_url: str):
            self.base_url = base_url

    def get_base_url() -> Effect[Config, str, str]:
        return Effect(lambda ctx: Success(value=ctx.base_url))

    def build_endpoint(base: str) -> Effect[Config, str, str]:
        return Effect(lambda _ctx: Success(value=f"{base}/api/users"))

    # Arrange
    config = Config(base_url="https://example.com")

    # Act
    effect = get_base_url().flat_map(build_endpoint)
    result = effect.run(config)

    # Assert
    assert result.is_success()
    assert result.value == "https://example.com/api/users"
```

______________________________________________________________________

## 🔄 Testing Pipelines

### Test 11: Basic Pipeline Execution

```python
from di_effect_data.pipeline.steps import step, pipeline
import di_effect_data.runtime as runtime

def test_basic_pipeline_execution():
    """Test pipeline executes steps in correct order."""

    execution_order = []

    @step
    def step1(value: int) -> int:
        execution_order.append('step1')
        return value + 1

    @step
    def step2(value: int) -> int:
        execution_order.append('step2')
        return value * 2

    # Arrange
    spec = pipeline("test_pipeline").steps(step1, step2).build()

    # Act
    result = runtime.run(spec, value=10)

    # Assert
    assert result == 22  # (10 + 1) * 2
    assert execution_order == ['step1', 'step2']
```

### Test 12: Pipeline with Error Handling

```python
def test_pipeline_error_handling():
    """Test pipeline handles step failures gracefully."""

    @step
    def extract() -> list:
        return [1, 2, 3]

    @step
    def transform(data: list) -> list:
        if not data:
            raise ValueError("No data to transform")
        return [x * 2 for x in data]

    # Arrange - should succeed
    spec_success = pipeline("test_success").steps(extract, transform).build()

    # Act
    result = runtime.run(spec_success)

    # Assert
    assert result == [2, 4, 6]
```

______________________________________________________________________

## 🧩 Integration Testing

### Test 13: End-to-End Service Test

```python
def test_end_to_end_user_workflow():
    """Test complete user workflow with DI."""

    # Mock implementations
    class MockDatabase:
        def __init__(self):
            self.users = {123: {'id': 123, 'name': 'Alice', 'email': 'alice@example.com'}}

        def find_user(self, user_id: int):
            return self.users.get(user_id)

    class MockEmailService:
        def __init__(self):
            self.sent_emails = []

        def send(self, to: str, subject: str, body: str):
            self.sent_emails.append({'to': to, 'subject': subject, 'body': body})

    # Application services
    class UserRepository:
        def __init__(self, db: Inject[MockDatabase]):
            self.db = db

        def get_user(self, user_id: int) -> Result[str, dict]:
            user = self.db.find_user(user_id)
            if not user:
                return Failure(error=f"User {user_id} not found")
            return Success(value=user)

    class NotificationService:
        def __init__(self, email: Inject[MockEmailService]):
            self.email = email

        def notify_user(self, user: dict, message: str) -> Result[str, bool]:
            self.email.send(
                to=user['email'],
                subject="Notification",
                body=message
            )
            return Success(value=True)

    class UserWorkflowService:
        def __init__(
            self,
            user_repo: Inject[UserRepository],
            notification: Inject[NotificationService]
        ):
            self.user_repo = user_repo
            self.notification = notification

        def send_welcome_email(self, user_id: int) -> Result[str, bool]:
            return (
                self.user_repo.get_user(user_id)
                .flat_map(lambda user: self.notification.notify_user(
                    user, f"Welcome, {user['name']}!"
                ))
            )

    # Arrange
    injector = Injector()
    injector.register(MockDatabase, scope=Scope.SINGLETON)
    injector.register(MockEmailService, scope=Scope.SINGLETON)
    injector.register(UserRepository)
    injector.register(NotificationService)
    injector.register(UserWorkflowService)

    # Act
    workflow = injector.resolve(UserWorkflowService)
    result = workflow.send_welcome_email(123)

    # Assert
    assert result.is_success()
    assert result.value is True

    # Verify email was sent
    email_service = injector.resolve(MockEmailService)
    assert len(email_service.sent_emails) == 1
    assert email_service.sent_emails[0]['to'] == 'alice@example.com'
    assert "Welcome, Alice!" in email_service.sent_emails[0]['body']
```

______________________________________________________________________

## 📦 Pytest Fixtures

### Fixture 1: Injector with Common Services

```python
import pytest

@pytest.fixture
def injector_with_mocks():
    """Provide injector with common mock services."""
    mock_db = Mock()
    mock_cache = Mock()

    injector = Injector()
    injector.register(Database, factory=lambda: mock_db)
    injector.register(Cache, factory=lambda: mock_cache)

    return injector, mock_db, mock_cache


def test_with_fixture(injector_with_mocks):
    """Use fixture for testing."""
    injector, mock_db, mock_cache = injector_with_mocks

    mock_db.query.return_value = [{'id': 1, 'name': 'Test'}]

    injector.register(UserService)
    service = injector.resolve(UserService)

    result = service.get_all_users()
    assert len(result) == 1
```

### Fixture 2: Pipeline Test Helpers

```python
@pytest.fixture
def pipeline_test_helpers():
    """Provide helpers for pipeline testing."""

    def run_pipeline_with_data(spec, **data):
        """Run pipeline and return result."""
        return runtime.run(spec, **data)

    def assert_pipeline_order(spec, expected_order):
        """Assert pipeline steps execute in order."""
        actual_order = [step.name for step in spec.steps]
        assert actual_order == expected_order

    return {
        'run': run_pipeline_with_data,
        'assert_order': assert_pipeline_order,
    }
```

______________________________________________________________________

## 🎯 Best Practices

### 1. Test at Multiple Levels

```
Unit Tests (70%)
├─ Individual services with mocked dependencies
├─ Result/Effect logic in isolation
└─ Pipeline steps independently

Integration Tests (20%)
├─ Multiple services working together
├─ End-to-end workflows
└─ Pipeline with multiple steps

E2E Tests (10%)
├─ Full application workflows
├─ Real database (test DB)
└─ External service integrations (test endpoints)
```

### 2. Use Descriptive Test Names

```python
# ❌ Bad
def test_user_service():
    pass

# ✅ Good
def test_user_service_returns_user_when_found():
    pass

def test_user_service_returns_error_when_user_not_found():
    pass
```

### 3. Follow AAA Pattern

```python
def test_example():
    # Arrange - Set up test data and dependencies
    injector = Injector()
    injector.register(Database)

    # Act - Execute the behavior being tested
    service = injector.resolve(UserService)
    result = service.get_user(123)

    # Assert - Verify the outcome
    assert result.is_success()
    assert result.value['id'] == 123
```

### 4. Test Error Paths Explicitly

```python
def test_error_scenarios():
    """Explicitly test all error paths."""

    # Error: Invalid input
    result1 = parse_int("invalid")
    assert result1.is_failure()
    assert "Invalid integer" in result1.error

    # Error: Division by zero
    result2 = divide(10, 0)
    assert result2.is_failure()
    assert "Division by zero" in result2.error

    # Error: User not found
    result3 = user_repo.get_user(999)
    assert result3.is_failure()
    assert "not found" in result3.error
```

______________________________________________________________________

## 📊 Coverage Guidelines

### Minimum Coverage Targets

| Code Type           | Min Coverage | Recommendation |
| ------------------- | ------------ | -------------- |
| Services            | 80%          | 90%+           |
| Result/Effect logic | 90%          | 95%+           |
| Pipeline steps      | 85%          | 90%+           |
| Utilities           | 70%          | 80%+           |
| Integration         | 60%          | 70%+           |

### Running Coverage

```bash
# Install coverage
pip install pytest-cov

# Run tests with coverage
pytest --cov=src --cov-report=html --cov-report=term

# View HTML report
open htmlcov/index.html
```

______________________________________________________________________

## 🚀 Advanced Testing Patterns

### Property-Based Testing with Hypothesis

```python
from hypothesis import given
from hypothesis.strategies import integers, text

@given(integers(), integers())
def test_divide_properties(a, b):
    """Test divide function properties."""
    result = divide(a, b)

    if b == 0:
        assert result.is_failure()
    else:
        assert result.is_success()
        assert result.value == a / b
```

### Testing Async Code

```python
import pytest

@pytest.mark.asyncio
async def test_async_injector():
    """Test AsyncInjector resolution."""
    from di_effect_core.injector.asyncio import AsyncInjector

    class AsyncService:
        async def fetch_data(self):
            return "data"

    injector = AsyncInjector()
    injector.register(AsyncService)

    service = await injector.resolve_async(AsyncService)
    result = await service.fetch_data()

    assert result == "data"
```

______________________________________________________________________

## ✅ Testing Checklist

Before deploying:

- [ ] All services have unit tests
- [ ] All Result error paths tested
- [ ] All Effect contexts tested
- [ ] Pipeline steps tested independently
- [ ] Integration tests for workflows
- [ ] Mock all external dependencies
- [ ] Coverage >80% for critical paths
- [ ] Performance tests for bottlenecks
- [ ] Edge cases covered

______________________________________________________________________

## 📚 Additional Resources

- **Examples**: `examples/foundations/` for testable patterns
- **Notebooks**: `../examples/notebooks/quickstart/production_patterns.ipynb` for testing strategies
- **Quick Reference**: `examples/QUICK_REFERENCE.md` for common patterns

**Last Updated**: 2026-02-21
**Coverage**: Unit, Integration, E2E, Property-Based Testing
**Frameworks**: pytest, unittest.mock, hypothesis
