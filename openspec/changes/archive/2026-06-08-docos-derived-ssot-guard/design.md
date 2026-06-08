# Design: DocOS Derived SSOT Guard

## Boundary

This change does not create a new DocOS lifecycle, registry, or checker. It extends the existing
semantic-audit derived report because the issue is a cross-field semantic contradiction in current
DocOS metadata:

- `authority = "derived"` says the document is a view.
- `_generated/` placement says the document is generated projection output.
- `source_of_truth = true` says the document owns truth.

Those claims cannot all hold under the adopted DocOS model.

## Implementation

The semantic audit already builds a catalog payload that propagates registry fields. The guard uses
that payload and adds one findings category:

- `authority`: rows where `authority == "derived"` and `source_of_truth is true`;
- `authority`: rows under `_generated/` where `source_of_truth is true`.

The finding remains in semantic-audit output so routing stays explicit. Registry data remains the
source input, catalog remains a derived projection, and semantic audit remains a derived governance
view.

## Non-Goals

- Do not introduce a separate `ssot-audit` command.
- Do not change historical archive documents.
- Do not reinterpret canonical ADR/DEC/guide rows that legitimately own source truth.
