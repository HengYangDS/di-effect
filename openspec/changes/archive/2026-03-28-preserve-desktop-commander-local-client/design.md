# Design: Preserve Desktop Commander for Local-Client MCP Targets

______________________________________________________________________

## Context

The MCP governance split already models three separate concerns:

- `catalog.toml` owns concrete server identity and component exports.
- `assembly.toml` owns profile composition.
- `targets.toml` owns target-specific payload adaptation.

`desktop-commander` is part of the shared-core export set in `catalog.toml`, so removing it
from `local-client` targets is a narrow adaptation choice rather than a profile or catalog
decision. The new requirement is to keep that server available in local-client MCP configs.

______________________________________________________________________

## Decision

### 1. Preserve shared-core ownership during local-client adaptation

The `local-client` target family will stop removing `desktop-commander`. This keeps
target adaptation focused on the one compatibility mutation still required today:
replacing semantic `memory` with the stdio-safe fallback.

Why this shape:

- It keeps the target rule minimal and directly aligned with the new requirement.
- It avoids re-modeling `desktop-commander` as a special-case profile or catalog export.
- It lets install, sync, and repo-local rendering stay driven by the same tracked target
  rules without Python-only exceptions.

### 2. Enforce preservation in the render contract

The render contract check will now treat removal or mutation of `desktop-commander` in the
local-client adaptation path as drift. Tests for config sanitization, install, and repo-local
sync will assert that the server remains present while semantic memory still falls back to
the official `server-memory` payload.

Why this shape:

- The failure mode is no longer "server must be removed"; it is "shared-core server must
  survive target adaptation".
- Contract coverage needs to guard both the tracked rule and the generated `.ai` projection.

### 3. Ignore broken-resource noise after successful desktop-commander handshakes

`desktop-commander` on Windows can complete initialize/list-tools successfully and then raise
`BrokenResourceError` while the stdio client is tearing down. Smoke should preserve the
successful payload in that narrow case instead of reporting a false failure.

Why this shape:

- The server is already proven usable at the MCP protocol level before teardown starts.
- The failure mode is isolated to stdio shutdown, so it should not mask real startup,
  listing, or tool-call failures.
- The ignore rule stays narrow by matching only broken-resource leaves after a successful
  payload has already been built.

______________________________________________________________________

## Non-Goals

- No change to the `desktop-commander` package version or launch command.
- No change to default profile composition or component ownership.
- No change to semantic-memory replacement behavior for local-client targets.
