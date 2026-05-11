# di-effect-ai

AI adapter helpers for di-effect.

---

## Modules

- `di_effect_ai.prompts`
- `di_effect_ai.providers.openai`
- `di_effect_ai.providers.langchain`
- `di_effect_ai.providers.llama_index`
- `di_effect_ai.providers.mcp`
- `di_effect_ai.tooling.registry`

---

## Usage

```python
from di_effect_ai.providers.openai import openai_chat_completion
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `langchain`
- `llama-index`
- `mcp`
- `openai`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][ref-1]

[ref-1]: ../../docs/guides/reference/quick-reference.md
