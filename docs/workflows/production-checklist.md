# Production Checklist

Before deploying a HydraDB-backed app:

- [ ] Store API keys in a secrets manager; never hardcode them.
- [ ] Handle `HydraDBError` / 429 with exponential backoff.
- [ ] Run ingestion status checks in a background job, not the request path.
- [ ] Use one database per customer for strict isolation.
- [ ] Use metadata filters for department or project scoping.
- [ ] Choose `mode="fast"` when latency matters; `mode="thinking"` when quality matters.
- [ ] Strip notebook outputs before committing.
