# Design

This phase limits edits to call sites where the boolean literal can be mapped to a named parameter
without changing callable contracts.

The cleanup prefers explicit keywords over helper wrappers. It does not add alias surfaces or
signature compatibility shims. If a call cannot be mapped confidently, it remains in the advisory
budget for a dedicated rule-specific pass.
