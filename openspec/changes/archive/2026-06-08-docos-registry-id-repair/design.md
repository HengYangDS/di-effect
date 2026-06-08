# Design: docos-registry-id-repair-20260608

## Decision

Preserve the new blueprint IDs and move the four migrated operations documents to the next free OPS
ID block, `DOC-OPS-057..060`.

## Rationale

The blueprint documents come from current operations blueprint authority on `dev`. The closeout and
continuity files were already path-stable after the planning sediment move, so renumbering their
registry IDs is the smallest repair that restores uniqueness without moving files or adding redirect
surfaces.

## Boundaries

- The registry remains the only source of document IDs.
- Generated catalog and fact-ledger files remain derived.
- No document prose or navigation semantics change in this repair.
