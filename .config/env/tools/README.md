# Tools Runtime Env

Runtime env templates for tool stacks.

## Files

- `.env.tools.example`: template (copy to `.env.tools.local`).
- `.env.tools.local`: local runtime config (gitignored).

---

## Usage

Compose stacks read values from `.config/env/tools/.env.tools.local`.

Optional globals:

- `DI_EFFECT_DEFAULT_HOST`
- `DI_EFFECT_DEFAULT_BIND_HOST`
- `DI_EFFECT_DEFAULT_PORT`
