# Integration Examples

**Integrate di-effect with popular frameworks and libraries.**

## Available Integrations

- **`web_flask.py`** - Flask/WSGI application integration
  *Integrate DI into Flask request lifecycle*

- **`database.py`** - Database connection factories with DI
  *Manage database connections using DI patterns*

## Prerequisites

- Complete [../basics/](../basics/)
- Understand [../patterns/](../patterns/) (recommended)

## Running

```bash
python -m examples.integrations.web_flask
python -m examples.integrations.database
```

## Key Concepts

- **Request-scoped services** - Create services per request
- **Resource management** - Handle connections and cleanup
- **Framework integration** - Adapt DI to existing frameworks
- **Lifecycle hooks** - Integrate with framework lifecycle

## Real-World Usage

These examples show how to use di-effect in production applications.

See [../real_world/](../real_world/) for complete application examples.
