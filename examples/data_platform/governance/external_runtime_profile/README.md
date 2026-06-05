# External Runtime Profile Fixture

This fixture is a minimal non-`di-effect` project shape for the Gate A external governance runtime.
It is intentionally small: one Python source file, one explicit proof command, and one local
evidence sink.

Run it from a checkout with `di-effect` installed:

```bash
di-effect repo governance external-run \
  --profile examples/data_platform/governance/external_runtime_profile/governance-profile.json \
  --filesystem-runtime \
  --output summary
```

Expected behavior:

- observe mode runs only observe/advise filesystem adapters;
- proof execution is explicit through the profile command;
- mutation, block, auto, and rollback remain unsupported and not executed;
- state, advice, proof, evidence bundle, Chronicle, and projection artifacts are written under
  `var/evidence/external-runtime-profile/` relative to this fixture.
