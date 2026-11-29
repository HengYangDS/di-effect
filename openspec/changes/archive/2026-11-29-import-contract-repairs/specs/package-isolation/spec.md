## ADDED Requirements

### Requirement: Optional Vendor SDKs Are Not Imported With Import Statements

A package module MUST NOT import, with an import statement outside a type-checking block, a
third-party distribution that a package of the repository declares as an extra, unless the module's
own package declares that distribution as a base dependency.

#### Scenario: an optional vendor SDK imported with an import statement fails

- GIVEN a package of the repository declares a third-party distribution as an extra
- WHEN a package module imports that distribution with an import statement outside a type-checking
  block, and the module's own package does not declare it as a base dependency
- THEN the repository's unit tests MUST fail and name the module, the line and the imported module

### Requirement: Modules Loaded By Name Belong To Declared Distributions

Every module that a package module loads by a literal name MUST belong to the standard library, to
the module's own package, or to a distribution that its own package declares as a base dependency or
in an extra.

#### Scenario: a module loaded by name from an undeclared distribution fails

- GIVEN a package module loads a module by a literal name
- WHEN that module belongs neither to the standard library, nor to the module's own package, nor to a
  distribution that its own package declares
- THEN the repository's unit tests MUST fail and name the module, the line and the loaded name

### Requirement: Optional Distributions Have Package Catalog Records

Every third-party distribution that a package declares as an extra MUST have a record in the package
catalog of `di-effect-core`, which maps it to its import path.

#### Scenario: an extra without a catalog record fails

- GIVEN a package declares a third-party distribution as an extra
- WHEN the package catalog holds no record for that distribution
- THEN the repository's unit tests MUST fail and name the distribution
