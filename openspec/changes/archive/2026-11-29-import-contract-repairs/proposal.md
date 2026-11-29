# Proposal: Check Imports Of Removed Names And Of Optional Vendor SDKs

## Why

This is group A of the Change `ruling-and-code-repairs`, which leaves it as a Change of its own
(decision 21). It repairs units U13 and U18 of the study `docs/research/ruling-and-code-differences.md`;
decision and item numbers below are those of the study's pages.

- U13. The contract `no-removed-distribution` forbids the five distributions removed on 2026-11-14. An
  import of the forwarding packages removed in May, or of a historical name that DR-0040 lists, passes.
- U18. Decision 10 keeps the placement of provider code and asks for two checks: a vendor SDK is never
  imported with an import statement, and every site that loads a module by name loads one that its own
  package declares. Neither check exists, and both pass on today's code.

## What Changes

- The contract `no-removed-distribution` forbids 26 names: the five it names, `di_effect_compat` and
  `di_effect_foundation`, and the module form of the nineteen historical names of DR-0040
  (`di_effect_async` to `di_effect_perf`).
- A repository test reads the nine package manifests and the package catalog of `di-effect-core`,
  which maps the optional third-party distributions to their import paths, and checks three rules:
  - Every third-party distribution that a package declares as an extra has a catalog record. The
    catalog gains the one record it lacks, `immutables`.
  - No module imports, with an import statement outside a type-checking block, a distribution that a
    package declares as an extra, unless its own package declares that distribution as a base
    dependency.
  - Every call that loads a module by a literal name (`import_sdk`, `importlib.import_module`,
    `__import__`, `importlib.util.find_spec`) names a module of the standard library, of its own
    package, or of a distribution that its own package declares.
- `package-isolation` gains three requirements, one for each rule.
- Decision 10 named an import-linter contract for the second rule. The test holds it instead, because
  a contract would keep a second, hand-written list of import roots beside the catalog. The decision's
  page records this, with the per-module judgement that decision 10 left to this unit, and the
  proposal of `ruling-and-code-repairs` says it in its U18 line.
- `CONTRIBUTING.md` names the test in its packaging convention, and the evidence of DR-0008, DR-0032
  and DR-0040 says what the contract now refuses.

Out of scope: the rulings of DR-0008, DR-0040 and DR-0041, which the Change
`decision-record-amendments` amends, and of DR-0032, which no admitted Change amends; row DR-0032:126, closed by task 5.5 of the Change
`tooling-core-runtime-convergence` when the script left the tree on 2026-11-21; and moving any module
between packages, which the per-module judgement defers to group D.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: three new requirements, "Optional Vendor SDKs Are Not Imported With Import
  Statements", "Modules Loaded By Name Belong To Declared Distributions" and "Optional
  Distributions Have Package Catalog Records".

## Impact

- Behaviour: `ecosystem_package_ids()` of `di-effect-core` lists one more package, `immutables`. The
  `imports` session refuses an import of 21 more names, and the unit suite gains one module with three
  tests.
- Files: `.config/checks/import-linter/import-linter.toml`, the catalog modules `ids.py` and
  `packages.py` under `di_effect_core/optional/_catalog/`, `tests/unit/repository/test_vendor_imports.py`,
  `CONTRIBUTING.md`, DR-0008, DR-0032 and DR-0040, and the page
  `docs/research/ruling-and-code-differences/decisions.md`. The proposal of `ruling-and-code-repairs`
  is amended in a commit of its own.
- Shared with another group: item 23 of group C names a new subpackage in the contract `core-layers`
  of the same import-linter file. This Change touches only `no-removed-distribution`.
