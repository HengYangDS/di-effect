## ADDED Requirements

### Requirement: Remote Changed-Scope Import Style Uses Full Module Namespace Imports

Remote changed-scope policy proof MUST reject package submodule projection imports and require full
module namespace imports for module bindings.

#### Scenario: remote pushed delta rejects package submodule projection imports

- GIVEN a pushed branch delta touches Python modules or tests
- WHEN remote changed-scope policy runs the import-style proof
- THEN submodule namespace bindings MUST use `import package.submodule as local_name`
- AND `from package import submodule` forms MUST fail with the concrete file and line.
