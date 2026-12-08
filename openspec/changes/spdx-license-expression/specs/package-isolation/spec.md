# Spec Delta

## Purpose

A licence that only the `LICENSE` file states is invisible to the tools that read package metadata,
so every manifest names it in the form the packaging standard defines.

## ADDED Requirements

### Requirement: Every Manifest Names The Licence By One SPDX Expression

The root manifest and every package manifest SHALL declare the licence that the tracked `LICENSE`
grants as one SPDX expression, the same expression in each, and a package built with the declared
build backend MUST carry that expression as its licence expression rather than as free text.

#### Scenario: Every manifest declares the same expression

- **WHEN** the root manifest and the package manifests are read
- **THEN** each declares the licence as the SPDX expression `Apache-2.0`, and none declares it as a
  table of free text

#### Scenario: A built package carries the expression

- **WHEN** a package is built with a build backend release the manifest admits
- **THEN** its metadata names `Apache-2.0` as its licence expression
