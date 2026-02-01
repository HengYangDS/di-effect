# di-effect-distributed

Distributed compute helpers for di-effect.

Focus:
- Dask client helpers and scoped bindings
- Ray runtime helpers and shutdown coordination

Public API notes:
- `di_effect_distributed.clients.create_dask_client` creates a Dask client.
- `di_effect_distributed.clients.dask_client_scope` binds a client to the request scope.
- `di_effect_distributed.clients.init_ray` initializes a Ray runtime.
- `di_effect_distributed.clients.ray_runtime_scope` manages Ray lifecycle.
