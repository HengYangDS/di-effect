# Design

## Decision

Keep the compatibility runner internal and repo-local. Registering it as a public command-plane leaf
would create a new command surface solely to satisfy an implementation detail. A file-path
subprocess keeps the process isolation that pydoclint needs while avoiding repo-owned `python -m`
callsites.

## Reuse

- Reuse the existing pydoclint wrapper and runner.
- Reuse the existing execution-boundary checker as the regression proof.
- Reuse runtime-readiness as the capability surface because this repairs the Cyclopts pilot's Python
  quality runtime boundary.

## Boundaries

- The runner remains an implementation detail of `di-effect repo check quality pydoclint`.
- No new CLI command, forwarding shell, or alias surface is introduced.
- The runner path is resolved from the active repository root and is not presented as user guidance.
