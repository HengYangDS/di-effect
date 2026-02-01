# di-effect-reactive

Reactive stream helpers for di-effect.

Focus:
- Observable adapters with optional RxPY integration
- Backpressure helpers for bounded buffers

Public API notes:
- `di_effect_reactive.reactive.to_observable` creates an observable.
- `di_effect_reactive.reactive.collect_observable` collects observable items.
- `di_effect_reactive.reactive.apply_backpressure` applies backpressure policies.
