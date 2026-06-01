# Monitoring Setup

## Metrics
- Backend exposes Prometheus metrics at `/metrics`.
- Suggested alerts: latency p95, error rate, hallucination_rate > 0.05.

## Tracing
- OTLP exporter enabled; point `RAG_OTEL_EXPORTER_OTLP_ENDPOINT` to Jaeger/Tempo.
- Key spans: `RAG.retrieve`, `LLM.generate`, `Validator.check`.

## Grafana
- Add Prometheus and Jaeger/Tempo data sources.
- Create dashboards for QPS, latency, cache hit rate, token usage.
