# Change: promotion-readiness-dependency-contract

## Why

Strict push showed that the promotion-readiness module imported git and host-env internals directly
from `repo.autonomy`, violating the module dependency contract. The readiness surface needs those
facts, but it must acquire them through an allowed boundary.

## What Changes

- Route workspace git facts through process execution rather than direct git helper imports.
- Route host-env readiness through the `env doctor` command-plane boundary rather than direct
  host-env runtime imports.
- Keep promotion-readiness read-only and fail-closed.
