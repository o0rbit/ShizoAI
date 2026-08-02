"""
OpenTelemetry Instrumentation
===============================
Phase 4: Tracing & Spans für distributed tracing.
Phase 8C (2026-07-06): Adds `RequestIdFilter` so every log record carries the
current request_id (read from the `request_id_var` ContextVar). The filter is
applied in main.py via `logging.getLogger().addFilter(RequestIdFilter())`.
Combined with a logging format that includes `%(request_id)s`, this gives
single-line per-request debugging across the whole app without threading
the request_id through every function signature.
"""
import logging
import time
import uuid
from typing import Optional, Callable
from functools import wraps
from contextvars import ContextVar

logger = logging.getLogger("shizoai_gateway")

# ── Context für Request ID ──
request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


class RequestIdFilter(logging.Filter):
    """Inject the current request_id into every LogRecord.

    Records that are emitted outside of a request (e.g. startup logs) get
    `request_id="-"` so the format string never raises KeyError.
    """
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            record.request_id = request_id_var.get() or "-"
        except Exception:
            record.request_id = "-"
        return True

class NoOpSpan:
    """No-Op Span wenn kein echter OTEL Collector konfiguriert."""
    def __init__(self, name: str):
        self.name = name
        self._start = time.time()
        self.attributes = {}
    
    def set_attribute(self, key: str, value):
        self.attributes[key] = value
    
    def add_event(self, name: str, attributes: dict = None):
        pass
    
    def end(self):
        duration = (time.time() - self._start) * 1000
        logger.debug(f"🔍 {self.name} ({duration:.2f}ms) {self.attributes}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.end()

class NoOpTracer:
    """No-Op Tracer wenn kein echter OTEL Collector konfiguriert."""
    def __init__(self, service_name: str = "shizoai-gateway"):
        self.service_name = service_name
    
    def start_span(self, name: str, context: dict = None) -> NoOpSpan:
        return NoOpSpan(name)
    
    def start_as_current_span(self, name: str):
        return NoOpSpan(name)

# ── Global Tracer ──
_tracer: Optional[NoOpTracer] = None

def get_tracer() -> NoOpTracer:
    """Get or create the global tracer."""
    global _tracer
    if _tracer is None:
        # Try to import real OpenTelemetry
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.resources import Resource
            
            provider = TracerProvider(
                resource=Resource.create({"service.name": "shizoai-gateway"})
            )
            trace.set_tracer_provider(provider)
            _tracer = trace.get_tracer("shizoai-gateway")
            logger.info("📡 OpenTelemetry tracer initialized")
        except ImportError:
            _tracer = NoOpTracer()
            logger.info("📡 NoOp tracer (OpenTelemetry not available)")
    
    return _tracer

def trace_request(endpoint: str = None):
    """
    Decorator für request tracing.
    
    Usage:
        @trace_request("mcp_order")
        async def mcp_order(request: TaskRequest):
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = get_tracer()
            span_name = endpoint or func.__name__
            
            with tracer.start_span(span_name) as span:
                request_id = request_id_var.get()
                if request_id:
                    span.set_attribute("request.id", request_id)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("response.status", "success")
                    return result
                except Exception as e:
                    span.set_attribute("response.status", "error")
                    span.set_attribute("error.message", str(e))
                    span.add_event("exception", {"exception.type": type(e).__name__})
                    raise
        
        return wrapper
    return decorator

def generate_request_id() -> str:
    """Generate a unique request ID."""
    return f"req_{uuid.uuid4().hex[:12]}"

def get_request_id() -> Optional[str]:
    """Get current request ID from context."""
    return request_id_var.get()

def set_request_id(request_id: str):
    """Set request ID in context."""
    request_id_var.set(request_id)
