# ADR-007: Exceptions Implementation Strategy

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

Status: Accepted Rationale: Document the decision and the error contract explicitly. Consequences:
All framework errors inherit from Error; tests verify context and fingerprint.

# Incorrect
