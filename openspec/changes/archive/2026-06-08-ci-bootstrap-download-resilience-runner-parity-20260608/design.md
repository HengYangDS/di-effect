# Design: CI Bootstrap Download Resilience And Runner Parity

---

## Decision

Keep `.config/ci/scripts/download_file.sh` as the single external download helper and extend it
instead of adding a second GitHub-release or mirror-specific wrapper.

The helper now treats a failed attempt with a non-empty temporary file as retryable partial state.
The next attempt uses `curl -C -` to resume the payload. If a server rejects range requests, the
helper removes the partial file and retries that attempt as a fresh download. This keeps large
release assets from restarting unnecessarily while preserving compatibility with simple HTTP
servers.

## Bounded Controls

- `DI_EFFECT_CI_DOWNLOAD_ATTEMPTS`: outer attempt budget.
- `DI_EFFECT_CI_DOWNLOAD_CONNECT_TIMEOUT_SECONDS`: connection establishment bound.
- `DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS`: total wall-time bound per curl invocation.
- `DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_LIMIT`: minimum sustained transfer rate.
- `DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_TIME_SECONDS`: low-speed grace window.

The default max-time increases because slow but progressing release downloads were observed in
hosted CI. The low-speed guard keeps that increase bounded and avoids indefinite stalls.

## Reuse Decision

`reuse=extend`: the existing helper already owns hosted/emulator external downloads, temp-file
staging, non-empty payload checks, and retry output. Extending it keeps authority local and avoids a
new wrapper surface.

## Risks

- Some HTTP servers may reject range resume. The helper handles curl range errors by removing the
  partial file and retrying a fresh download inside the same attempt.
- Longer max-time can increase single-job wall time when a mirror is slow. The low-speed guard and
  attempt budget bound that cost.
