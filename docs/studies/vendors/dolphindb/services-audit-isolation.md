# Ops Serving and Quality: Audit and Isolation

## DDB-11.07 Event Sourcing and Audit

- Record write events and change logs.
- Audit changes to critical views.
- Retain operator and script versions.
- Align audit metadata with DDB-10.01.03 in
  [`operations-metadata-isolation.md`](operations-metadata-isolation.md) (metadata registration).
- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-11.08 R&D and Production Isolation

- Use the isolation model per DDB-10.02 in
  [`operations-metadata-isolation.md`](operations-metadata-isolation.md) for pools, quotas, and
  tenant boundaries.
- Add audit coverage for cross-boundary reads/writes and test data promotion.
