# Design: Examples Notebook Static Governance

## Decision

Keep notebook proof static and catalog-bound. Extend `test_examples_index.py` with source-text
guards for known drift classes instead of adding a notebook execution runner.

## Rationale

The existing notebook boundary says notebooks are interactive references. Static JSON inspection is
the right proof layer for source cleanliness, canonical imports, and ordered quickstart narrative.
Executing notebooks would add optional runtime dependencies without making the tracked source more
canonical.

## Reuse Decision

Extend the existing examples integration test surface and repository JSON boundary helper. Do not
introduce a notebook runner or separate notebook lint command.

## Boundaries

- Source-text checks apply only to cataloged notebooks.
- `hello_di.ipynb` gets a targeted quickstart ordering check because it is the first DI entrypoint.
- Python examples remain the executable proof authority.
