"""OPTIONAL REFERENCE: in-process Prometheus and OpenTelemetry, no exporter network."""
def main():
    from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    registry=CollectorRegistry()
    count=Counter("advisory_requests","Eligible requests",["result"],registry=registry)
    latency=Histogram("advisory_latency_seconds","End to end seconds",
                      buckets=(.01,.025,.05,.1,.25,.5,1),registry=registry)
    provider=TracerProvider()
    spans=InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(spans))
    with provider.get_tracer("fleet-lab").start_as_current_span("advisory.infer") as span:
        span.set_attribute("model.version","candidate")
        with latency.time():
            # Replace with validated inference; never record raw prompts or payloads.
            count.labels(result="ok").inc()
    print(generate_latest(registry).decode())
    print("finished spans:",len(spans.get_finished_spans()))
    provider.shutdown()


if __name__=="__main__":
    main()
