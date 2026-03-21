# Proposal: Raise Documentation Size Thresholds to 800/1200

## Intent

Adjust documentation size governance to reduce soft-threshold noise while keeping a hard cap for oversized docs.

______________________________________________________________________

## Scope

In scope:

- Update doc size policy defaults in:
  - `.config/tooling/repo/doc_size.toml`
  - `.config/tooling/repo/doc_metrics.toml`
- Align policy default assertions in:
  - `tests/unit/di_effect_tooling/test_doc_size_policy.py`
  - `tests/unit/di_effect_tooling/test_doc_metrics_policy.py`

Out of scope:

- Code module size thresholds.
- Doc splitting/rebalancing work.
- Changes to exemption lists.

______________________________________________________________________

## Approach

Raise documentation thresholds from 600/900 to 800/1200 in policy TOML, update default-value tests accordingly, and verify via focused unit tests and doc checks.
