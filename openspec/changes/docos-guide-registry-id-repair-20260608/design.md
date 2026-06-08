# Design: docos-guide-registry-id-repair-20260608

## Decision

Preserve the experiment lane runbook as `DOC-GUIDE-040` and move the modern tooling replacement
matrix to the next free GUIDE ID, `DOC-GUIDE-041`.

## Rationale

The experiment lane runbook already occupies `DOC-GUIDE-040` in the guide reference sequence. The
modern tooling replacement matrix is the newer collision participant and can be renumbered without
changing its path, authority metadata, or inbound document links.

## Boundaries

- The registry remains the only source of document IDs.
- Generated catalog and fact-ledger files remain derived.
- No document prose or navigation semantics change in this repair.
