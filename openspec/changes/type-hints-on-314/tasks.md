# Tasks

## 1. Annotation reads

- [x] 1.1 Make `get_type_hints_cached` call `typing.get_type_hints`, and on `NameError` call it
      with `format=Format.FORWARDREF`. Verify: the tests of 2.1 to 2.4 pass.
- [x] 1.2 Pass `annotation_format=Format.FORWARDREF` to the six `inspect.signature` calls that read
      only parameter names and kinds. Verify: `git grep -n 'inspect.signature('` under `packages`
      lists none without it, and the test of 2.5 passes.
- [x] 1.3 Name `HttpStatusError.close` in the usage note of `network/http.py`.

## 2. Tests

- [x] 2.1 Add an injector test that resolves a constructor whose dependency hint is quoted.
- [x] 2.2 Add an injector test that resolves a constructor defined in a module with
      `from __future__ import annotations`.
- [x] 2.3 Add an injector test that breaks a cycle with `Lazy[Inject["B"]]`.
- [x] 2.4 Add a configuration test in which a two-level subclass reads its base's field from a
      mapping and returns it from `to_dict`.
- [x] 2.5 Add an injector test that registers and resolves a class with one parameter annotated by
      a name imported only for type checking, and change the reader's fallback test to expect a
      forward reference for that name only.

## 3. Gates

- [ ] 3.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 3.2 Run the official `openspec validate type-hints-on-314 --strict` and verify it passes.
