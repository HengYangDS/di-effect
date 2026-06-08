# Design: Structured Examples Catalog

## Decision

Use one immutable Python record per public example and keep existing tuple constants as derived
views. The record captures path, top-level subject, leaf, proof kind, support boundary, default
sweep membership, data-platform workflow membership, and opt-in e2e status.

## Rationale

`example_catalog.py` already owns executable workflow selection. Moving from parallel tuples to a
single record table reduces duplicate authority without changing command behavior. Tests can now
prove each public path has exactly one semantic classification and that workflow constants are
projections rather than independent facts.

## Reuse Decision

Reuse the existing examples workflow catalog owner and extend its internal representation. Do not
add a generated registry, new top-level examples metadata directory, or compatibility wrapper.

## Boundaries

- This phase changes catalog structure and validation only.
- Documentation projection and deeper code-shape cleanup remain separate examples phases.
- The e2e daily factor example stays opt-in and outside default/data-platform fast sweeps.
