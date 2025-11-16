from typing import Any, cast

from opentelemetry.instrumentation.sqlalchemy import (
    SQLAlchemyInstrumentor as BaseSQLAlchemyInstrumentor,
)
from opentelemetry.instrumentation.sqlalchemy.engine import EngineTracer
from opentelemetry.instrumentation.sqlalchemy.version import __version__
from opentelemetry.metrics import NoOpMeter, UpDownCounter
from opentelemetry.semconv.metrics import MetricInstruments
from opentelemetry.trace import Tracer, get_tracer
from opentelemetry.trace.span import Span
from sqlalchemy import Connection, Engine


class CustomEngineTracer(EngineTracer):
    def __init__(
        self,
        tracer: Tracer,
        engine: Engine,
        connections_usage: UpDownCounter,
        enable_commenter: bool = False,
        commenter_options: dict[str, str] | None = None,
    ) -> None:
        super().__init__(  # type: ignore
            tracer,
            engine,
            connections_usage,
            enable_commenter,
            commenter_options,
        )
        self._register_event_listener(  # type: ignore
            engine, "before_cursor_execute", self._before_cur_exec
        )

    def _before_cur_exec(
        self,
        conn: Connection,
        cursor: Any,
        statement: str,
        params: dict[str, Any],
        context: Any,
        _executemany: bool,
    ) -> tuple[str, dict[str, Any]]:
        statement, params = super()._before_cur_exec(  # type: ignore
            conn, cursor, statement, params, context, _executemany
        )

        connection_info = cast(dict[str, dict[str, str]], conn.info)
        query_name = connection_info.get("session_info", {}).get("query_name")
        span = cast(Span | None, getattr(context, "_otel_span", None))

        if query_name and span:
            if span.is_recording():
                span.set_attribute("db.query_name", query_name)

        return statement, params


class SQLAlchemyInstrumentor(BaseSQLAlchemyInstrumentor):
    def _instrument(self, **kwargs: Any) -> CustomEngineTracer:
        super()._instrument(**kwargs)  # type: ignore
        tracer_provider = kwargs.get("tracer_provider")
        tracer = get_tracer(
            __name__,
            __version__,
            tracer_provider,
            schema_url="https://opentelemetry.io/schemas/1.11.0",
        )

        meter = NoOpMeter(__name__)

        connections_usage = meter.create_up_down_counter(
            name=MetricInstruments.DB_CLIENT_CONNECTIONS_USAGE,
            unit="connections",
            description="The number of connections that are currently in state described by the state attribute.",
        )

        return CustomEngineTracer(
            tracer,
            cast(Engine, kwargs.get("engine")),
            connections_usage,
            cast(bool, kwargs.get("enable_commenter", False)),
            cast(dict[str, Any], kwargs.get("commenter_options", {})),
        )
