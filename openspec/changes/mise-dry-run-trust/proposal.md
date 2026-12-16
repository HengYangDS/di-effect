# Proposal: Trust the Test's Own Mise Config

## Why

`test_a_setup_that_cannot_render_fails` writes a `mise.toml` with a task that cannot render into a
temporary directory and expects `mise run --dry-run` to fail with a render error. Since mise
2026.12.9, a dry run no longer trusts an untrusted project: it fails at once with "Config files …
are not trusted", before it renders anything, unless mise may ask or `MISE_YES` answers for it. The
test therefore fails with that mise, because its assertion looks for "render" and finds the trust
error instead.

## What Changes

- The test trusts the one directory it writes, by adding it in front of mise's
  `MISE_TRUSTED_CONFIG_PATHS` for that test only. The dry run then reaches the render step, as it
  did on earlier mise releases.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- One unit test. The toolchain-setup gate, the pipelines and every other test are unchanged.
