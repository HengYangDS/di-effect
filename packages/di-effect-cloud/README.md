# di-effect-cloud

Cloud environment helpers for di-effect.

`di-effect-cloud` remains the staging host for cloud-specific residue while shared adapter
substrate converges in [`di-effect-adapters`](../di-effect-adapters/README.md).

______________________________________________________________________

## Modules

- `di_effect_cloud.credentials`
- `di_effect_cloud.oss`
- `di_effect_cloud.s3`

______________________________________________________________________

## Usage

```python
import di_effect_cloud.credentials
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## Optional extras

- `boto3`
- `oss`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
