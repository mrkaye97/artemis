from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased
from opentelemetry.trace import (
    NoOpTracerProvider,
    Tracer,
    get_tracer_provider,
    set_tracer_provider,
)

from artemis.config import settings

provider: TracerProvider | NoOpTracerProvider
span_processor: BatchSpanProcessor | SimpleSpanProcessor
otlp_exporter: OTLPSpanExporter | ConsoleSpanExporter


if settings.otel_exporter_otlp_endpoint:
    resource = Resource(
        attributes={SERVICE_NAME: settings.otel_exporter_service_name or "artemis"}
    )

    sampler = TraceIdRatioBased(settings.otel_exporter_sample_ratio)

    provider = TracerProvider(resource=resource, sampler=sampler)
    otlp_exporter = OTLPSpanExporter(
        endpoint=settings.otel_exporter_otlp_endpoint, insecure=True
    )
    span_processor = BatchSpanProcessor(otlp_exporter)
    provider.add_span_processor(span_processor)
else:
    provider = NoOpTracerProvider()

set_tracer_provider(provider)


def get_tracer(name: str) -> Tracer:
    return get_tracer_provider().get_tracer(name)
