# Design: strict-push-ty-repair

---

## Approach

The repair keeps changes local to the diagnostics from the strict push `ty` lane.

- Path helper signatures use concrete path reference types for values passed to `Path`.
- Runtime `Mapping` guards are followed by `typing.cast` so the static analyzer sees the narrowed
  key/value shape already required by the callers.
- `_bounded` becomes generic in coordination status so preserving a bounded preview does not erase
  element types.
- CLI summary formatting uses guarded integer conversion rather than direct `int(object)`.
- Transition pack selection narrows the optional pack object before passing it to a typed payload
  builder.

## Alternatives

- Disabling or bypassing `ty` in strict push was rejected because the diagnostics are small and can
  be fixed without changing runtime semantics.
