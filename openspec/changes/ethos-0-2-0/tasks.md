# Tasks

## 1. The bind

- [x] 1.1 Pin `github:HengYangDS/ethos` to 0.2.0 in `.config/mise/config.toml` and regenerate `.config/mise/mise.lock`. Done when `mise install --locked` installs 0.2.0 and `mise exec -- ethos --version` reports it.
- [x] 1.2 Rebind the lane's ETHOS hook to the installed 0.2.0 runtime. Done when `ethos --version` in the lane reports 0.2.0.
- [x] 1.3 Check the CI projection against 0.2.0's template. Done when `ethos lane project --check` reports conforming.
- [x] 1.4 Read which interpreter the `behavior` gate runs under 0.2.0 and record the release in `test_interpreter_matrix.py`. Done when the reading names the first declared interpreter and the test passes.
- [x] 1.5 Record the bind in `CHANGELOG.md`. Done when the Unreleased entry names 0.2.0 and the date.

## 2. Check the change

- [x] 2.1 Run the repository unit tests, the paradigm check and the Markdown, configuration and format checks. Done when all pass.
