# Design: CI Python Install Timeout Resilience

## Context

The hosted GitLab trace showed repeated uv download timeouts while installing the tracked dev lock
from the configured package mirror. The trace explicitly reported uv's current HTTP timeout as 30
seconds and recommended increasing it.

The existing SSOT is `.config/ci/scripts/install_python_dependencies.sh`; hosted GitLab, hosted
GitHub, and local emulators already route Python dependency bootstrap through that helper. The fix
therefore belongs in the helper rather than in individual job scripts.

## Decision

Set a helper-owned default `DI_EFFECT_CI_UV_HTTP_TIMEOUT` of 120 seconds and export
`UV_HTTP_TIMEOUT` only when the caller has not already set uv's native environment variable. This
keeps the default bounded, makes slow mirror downloads less fragile, and still lets a runner tighten
or loosen the timeout without editing templates.

## Proof

- Unit coverage asserts the installer owns the uv timeout contract.
- Documentation records the timeout beside retry and package-index behavior.
- OpenSpec records the hosted proof-lane expectation for bounded uv dependency install timeouts.
