# 4. Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 4.1 Thread Safety

| Standard term (EN) | Gloss (EN)   | Forbidden terms             | Notes          |
| ------------------ | ------------ | --------------------------- | -------------- |
| thread_safe        | thread-safe  | threadsafe, concurrent_safe | Parameter name |
| thread_local       | thread-local | threadlocal                 | Storage type   |
| lock               | lock         | mutex                       | Variable name  |
| atomic             | atomic       | -                           | Adjective      |

**Example**:

```python
# Correct
import threading
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

di = di.use(Injector())


@di.register(scope=Scope.SINGLETON)
class Service:
    def __init__(self) -> None:
        self._lock = threading.Lock()


# Incorrect
@di.register(threadsafe=True)  # use underscore separation
class BadService:
    pass
```

### 4.2 Async

| Standard term (EN) | Gloss (EN)     | Forbidden terms         | Notes       |
| ------------------ | -------------- | ----------------------- | ----------- |
| async              | async          | asynchronous            | Keyword     |
| await              | await          | -                       | Keyword     |
| AsyncInjector      | async injector | AsyncEffect, TaskEffect | Class name  |
| run                | async run      | run_async, arun         | Method name |

**Example**:

```python
# Correct
from typing import Any


class _HttpClient:
    async def get(self, url: str) -> Any:
        return {"url": url}


http_client = _HttpClient()
url = "https://example.com/data"


async def fetch_data() -> Any:
    result = await http_client.get(url)
    return result


from di_effect_core.injector.asyncio import AsyncInjector


async def run_flow() -> Any:
    async_injector = AsyncInjector()
    return await async_injector.run(fetch_data)


# Incorrect (deprecated name not allowed)
# await async_injector.run_async(fetch_data)
```

---
