# di-effect-cloud

Cloud environment helpers for di-effect.

`di-effect-cloud` remains the staging host for cloud-specific residue while shared adapter
substrate converges in [`di-effect-adapters`](../di-effect-adapters/README.md).

<<<<<<< HEAD
---
||||||| cdf0a5b61
---
>>>>>>> dev

## Modules

- `di_effect_cloud.credentials`
- `di_effect_cloud.oss`
- `di_effect_cloud.s3`

---

## Usage

```python
import di_effect_cloud.credentials
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `boto3`
- `oss`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
