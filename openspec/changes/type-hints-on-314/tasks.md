# Tasks

## 1. Annotation reads

- [x] 1.1 Make `get_type_hints_cached` call `typing.get_type_hints`, cache only its successful
      reads, and on `NameError` return each hint that contains an unresolvable name as one forward
      reference for the whole annotation. Verify: the tests of 2.1 to 2.6 pass.
- [x] 1.2 Pass `annotation_format=Format.FORWARDREF` to the six `inspect.signature` calls that read
      only parameter names and kinds. Verify: each call that `git grep -n -A2 'inspect.signature('`
      shows under `packages` passes it, and the tests of 2.5 and 2.7 pass.
- [x] 1.3 State in the usage note of `network/http.py` that a caller calls `HttpStatusError.close`
      on each error it discards.
- [x] 1.4 Name the current annotation reader in the reason that `.config/checks/ruff/ruff.toml`
      gives for ignoring `TC001` to `TC003`.
- [x] 1.5 Add a `Fixed` entry to the unreleased section of `CHANGELOG.md` for names imported only
      for type checking on Python 3.14.

## 2. Tests

- [x] 2.1 Add an injector test that resolves a constructor whose dependency hint is quoted.
- [x] 2.2 Add an injector test that resolves a constructor defined in a module with
      `from __future__ import annotations`.
- [x] 2.3 Add an injector test that breaks a cycle with `Lazy[Inject["B"]]`.
- [x] 2.4 Add a configuration test in which a two-level subclass reads its base's field from a
      mapping and returns it from `to_dict`.
- [x] 2.5 Add an injector test that registers and resolves a class with parameters annotated by a
      name imported only for type checking, alone and inside a marker, and a reader test that
      expects one forward reference for each such annotation.
- [x] 2.6 Add a reader test in which a name defined after a first read resolves on a second read.
- [x] 2.7 Add a test for each of the other five signature reads with a name imported only for type
      checking.
- [x] 2.8 Add a configuration test in which a field typed only for type checking leaves the other
      fields readable and a `ClassVar` that names that type stays out of the fields.

## 3. Gates

- [ ] 3.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 3.2 Run the official `openspec validate type-hints-on-314 --strict` and verify it passes.
