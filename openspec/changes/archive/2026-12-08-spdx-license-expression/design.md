# Design

## Context

Each package is built by Hatchling. Builds driven by uv take the backend from the root
`build-constraint-dependencies`, which pins `hatchling==1.33.0`; any other build frontend reads only
the package's own `[build-system] requires = ["hatchling"]`, which admits every release. A probe
built `di-effect-core` with the manifest's licence written as `license = "Apache-2.0"` under three
releases: Hatchling 1.26.3 accepted the string but wrote it as a free-text `License` field in
metadata version 2.3, while 1.27.0 and 1.33.0 wrote `License-Expression: Apache-2.0`.

## Goals / Non-Goals

**Goals:**

- Every manifest names the licence by the one SPDX expression the `LICENSE` text grants.
- A build by any frontend writes that expression as the licence expression.

**Non-Goals:**

- Naming a copyright holder, or shipping the licence text inside each distribution.

## Decisions

### D1 — One SPDX string in every manifest, root included

The root manifest is not built (`[tool.uv] package = false`), but it is the manifest that ETHOS
reads for the repository's licence, and it states the repository's facts. The packages carry the
same expression because they are distributed under the same licence; each states it itself rather
than inheriting it, since a built package is read without the repository around it.

### D2 — The build requirement floors Hatchling at 1.27.0

Without a floor, a frontend other than uv may pick a release before 1.27.0, which accepts the string
and silently writes free text. The floor `hatchling>=1.27.0` in each `[build-system]` turns that
into a release the frontend cannot select. The uv pin stays at 1.33.0, its latest stable release,
and satisfies the floor.

### D3 — A unit test reads the manifests

`tests/unit/repository/test_license_declaration.py` reads the root and package manifests and asserts
the expression and the floor, next to the other repository tests that read manifests. Building a
wheel in the test suite would prove the metadata directly but adds a build to every proof; the probe
above records that the floor's release writes the expression, and the floor is what the test holds
in place. The survey before writing the test found no installed skill, library entry or agent CLI
that compares the licence across manifests; ETHOS's paradigm check reads the root manifest alone.

## Risks / Trade-offs

- The SPDX expression and the `LICENSE` text can drift apart if the licence ever changes. The test
  checks that the `LICENSE` file is the Apache License 2.0 text, so a change to one fails until the
  other follows.
