# Proof Baseline Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Proof Gates Derive Compat Provider Dependency Ownership From Canonical Authority Policy

Repo-local proof gates MUST derive raw compat-provider dependency ownership from the tracked
compatibility-authority policy instead of maintaining standalone per-package forbidden-dependency
lists.

#### Scenario: policy lane fails a non-owner package that redeclares a raw compat provider

- GIVEN the tracked compatibility-authority policy assigns one raw provider dependency to a
  canonical authority owner package
- WHEN another governed package declares that raw provider dependency in `pyproject.toml` or an
  equivalent tracked dependency manifest
- THEN the proof gate MUST fail the package metadata
- AND the failure MUST identify the raw dependency and its canonical authority owner
- AND the owning package itself MAY continue to declare the raw provider dependency
