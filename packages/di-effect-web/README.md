# di-effect-web

Web integration helpers for di-effect.

Focus:
- Request-scoped context bindings
- ASGI/WSGI wrapper utilities

Public API notes:
- `di_effect_web.scopes.request_scope` manages request-level bindings.
- `di_effect_web.scopes.wrap_asgi_app` and `wrap_wsgi_app` are framework-agnostic.
- `di_effect_web.scopes.request_context_from_headers` builds RequestContext from headers.
- `di_effect_web.scopes.request_context_from_asgi_scope` and `request_context_from_wsgi_environ` adapt common server inputs.
