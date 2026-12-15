# Tasks: Move Generated Output From `var/` to Its `build/` Homes

## 1. Products and examples

- [x] 1.1 Move the products' default output paths to their `build/` homes and the plugin scaffold
      to `plugins/<name>`; done when no module under `packages/*/src` defaults a path under `var/`.
- [x] 1.2 Move the examples' default outputs to their `build/` homes; done when no module under
      `examples/` defaults a path under `var/`.

## 2. Test harness

- [x] 2.1 Move Hypothesis's database, the requested reports and pytest-benchmark's storage under
      `build/`, and set `PYTHONDONTWRITEBYTECODE` before collection; done when the three defaults
      name `build/`.
- [x] 2.2 Run the export contract test and the `doctor plugins` tests in their temporary directory,
      and pass `-B` to every child interpreter started with `-I`; done when no test starts `-I`
      without `-B`.
- [x] 2.3 Update the tests and the snapshot that assert the moved defaults; done when they assert
      the new paths and pass.
- [x] 2.4 Add the focused test of the harness's homes; done when it fails with a home moved back into
      the checkout and passes as written.

## 3. Documentation and settings

- [x] 3.1 Name the `build/` homes in `packages/README.md`, the examples' guides, `tests/README.md`,
      `CONTRIBUTING.md` and the reference guides; done when no live guide names `var/` as a home.
- [x] 3.2 Remove `var/` from `.gitignore`, from the Ruff, markdownlint, Prettier and lychee
      exclusions and from the export-boundary scan, and record the moved defaults in
      `CHANGELOG.md`; done when the checks pass.

## 4. Verification

- [x] 4.1 Run the unit and integration trees in the lane with a `var/` created beforehand; done when
      the runs leave nothing new outside `.venv/` and `build/`.
- [x] 4.2 Get the independent review of the whole change and answer every finding.
