---
Status: stable
Date: 2026-04-14
---

# Overview and Fit: SDK and Plugin Updates

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## DDB-01.06 SDK and Plugin Updates

- Baseline versions follow DDB-01.09 in
  [fit-assessment-version-facts.md](./fit-assessment-version-facts.md); revalidate on upgrades.
- Python API 3.0.3 improvements: drop Python 3.6 and 3.7, add Python 3.13 support, add NumPy 2.x
  support, add `enableStreamTableTimestamp` for `MultithreadedTableWriter`, rename `createTable` to
  `createDimensionTable` with an alias, add a parser parameter to Session and DBConnectionPool, and
  improve logging for connection retries.
- Java API 3.00.4 improvements: add StreamingSQLClient, `MultithreadedTableWriter` support for Orca
  stream tables, new vector creation helpers, expanded primitive support for BasicDoubleVector and
  BasicFloatVector, and improved vector append behavior.
- Plugin 3.00.0 highlights: awss3 private endpoint support, Kafka SSL authentication, httpClient
  `httpPut` and `httpDelete`, gurobi and LDAP first releases, kdb+ nested list support and
  compression, xgboost 2.0 support, and WebSocket bug fixes.
- Sources: DDB-90.01.05 in [references-readme.md](./references-readme.md).