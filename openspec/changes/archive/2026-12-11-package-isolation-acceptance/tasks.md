# Tasks

## 1. The spec delta

- [x] 1.1 Move the supply requirement to the new capability `declared-supply`, unchanged and with a
      Purpose, and remove it from `package-isolation` with its reason and migration. Done when
      `openspec validate package-isolation-acceptance --strict` passes and the archived
      `declared-supply` spec carries one requirement and seven scenarios.
- [x] 1.2 Restate the namespace requirement: the boundary clause states no code, no public name and
      no `__all__`; the prefix family is a declared exception with a reason and a removal condition.
      Done when the MODIFIED block keeps both scenarios and the archive creates no scenario the main
      spec lacked.
- [x] 1.3 Add an acceptance line to every remaining scenario of `package-isolation`, and add
      `package-isolation` to `BOUND`. Done when both binding tests pass for it.

## 2. The tests that falsify each clause

- [x] 2.1 Add `tests/unit/repository/test_package_isolation.py` with: no repeated requirement in one
      list; distinct marker variants kept; every package `__init__.py` declaration-only; no package
      root symbol imported by the tree or the documents; the declared prefix families equal the ones
      in the tree and an undeclared one or a removed member is reported; each package's own wheel
      installs alone with exactly the internal distributions it declares, imports every module and
      brings nothing from a directory; deptry refuses an
      undeclared import; every manifest declares the supported range; the changelog names the
      released version; no manifest declares a removed distribution. Done when each test passes and
      each fails when its subject is broken.
- [x] 2.2 Add `test_a_missing_interpreter_fails_the_run` to `test_interpreter_matrix.py`. Done when a
      session naming an absent interpreter fails and names the version.
- [x] 2.3 Add `test_a_built_package_carries_the_licence_expression` to `test_license_declaration.py`.
      Done when each built wheel's METADATA carries `License-Expression` and no `License` field.
- [x] 2.4 Add `test_the_declared_setup_creates_the_environment_on_the_declared_interpreter` to
      `test_interpreter_matrix.py`. Done when `mise run bootstrap` into a scratch environment
      creates an interpreter of the declared version.

## 3. Verification

- [x] 3.1 Run the repository's own checks on the Change's files: `mise run fix`, the `lint`,
      `imports`, `deps` and `types` sessions, and the new and neighbouring tests. Done when each
      reports no finding.
- [x] 3.2 Break each new test's subject and confirm its test fails, then restore: a repeated
      requirement, a package `__init__` with a name, a package-root symbol import, a fourth prefix
      family, a manifest without the range, the changelog section, the licence expression.

## 4. The review's findings

An independent review read the whole Change before the proof. Five findings were answered.

- 1 and 2 The install-alone test installed the package's directory, so the workspace's
  `[tool.uv.sources]` resolved internal names to member directories and the package's own
  declarations went untested; and it needed a warm build cache. Answered in code: each package is
  built to its own wheel with `--no-sources`, installed from that wheel, and refused if any
  distribution arrived from a file URL.
- 3 A declared prefix family that collapsed to one member passed silently. Answered in code: the
  module stems are kept, and each declaration is held to the modules the tree still holds.
- 4 The setup scenario named only tests that read the command string. Answered in code: a new test
  runs the declared setup and reads the interpreter it creates.
- 5 The licence test read an installed distribution and accepted a free-text `License` field.
  Answered in code: it reads the built wheel's own METADATA and requires no `License` field.
- The nits (the docstring test's shape, two proposal counts, measured timings in the design, the
  scanned surfaces) were answered in the same commit.

## 5. The proof's environment

The first full proof of the rebased lane failed its `behavior` gate only where the proof runs,
not in the local checks: the install-alone test needed third-party wheels in a local `uv` cache,
which the proof's runner does not have. Answered in code: the test reads each wheel's internal
closure and installs it with `--no-deps`, and the third-party dependencies come from the
environment that runs the test, which declares every one of them. The gate then passed on the
runner as well as locally.
