# Design

## Reference Model

Ledger evidence is valid when it contains at least one repository-local support reference and every
parsed support reference resolves.

Supported reference shapes:

- local body anchors such as `[Decision](#decision)`;
- markdown links to repository files or repository files with anchors;
- bare repository paths such as `openspec/specs/.../spec.md#scenario-anchor`;
- proof/test selectors whose file path exists before the `::` selector.

External URLs are not accepted for ledger evidence because decision authority must remain auditable
from repository-local material.

## Shared Enforcement

The reference validator lives outside the metadata and mutation callers. Historical validation and
`di-effect docs decision update` call the same validator so authoring and checking do not diverge.

## Authority Delta

The existing placeholder classifier remains the base rule. This change extends the vocabulary for
maintenance-only authority text so future rows cannot say only that a record was updated; they must
state the concrete ruling, boundary, enforcement, or generated artifact change.
