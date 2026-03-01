# Performance Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Troubleshooting Guide](../06_TROUBLESHOOTING.md)

Before deploying to production:

- [ ] **Compilation**: `auto_compile=True` enabled
- [ ] **Caching**: Cache hit rate > 80%
- [ ] **Latency**: P99 resolution < 50ms
- [ ] **Memory**: No memory leaks observed
- [ ] **Graph size**: < 1000 dependencies
- [ ] **Depth**: Max stack depth < 20
- [ ] **Benchmarks**: All benchmarks passing
- [ ] **Monitoring**: Metrics exported
- [ ] **Alerts**: Performance alerts configured
