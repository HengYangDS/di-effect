# di-effect-cli

CLI helpers for di-effect.

______________________________________________________________________

## Modules

- `di_effect_cli.cli`
- `di_effect_cli.doctor`

`di-effect-cli` is the local human and agent surface for the repository system.
Shared invocation contracts now live under `di_effect_surface.invocation`.

______________________________________________________________________

## Usage

```python
import di_effect_cli.cli
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## CLI

- `di-effect`

Run the command with --help for usage and options.

______________________________________________________________________

## Optional extras

- `rich`
- `tqdm`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
