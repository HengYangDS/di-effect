# ADR-007: Exceptions Implementation Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Glossary](../03_GLOSSARY.md)

Status: Accepted Rationale: Document the decision and the error contract explicitly. Consequences:
All framework errors inherit from Error; tests verify context and fingerprint.

## Incorrect
