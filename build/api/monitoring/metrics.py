"""
Metrics Collector — Request & System Metrics
============================================
Phase 4: Sammelt Metriken für Monitoring.
"""
import logging
import time
from dataclasses import dataclass, field
from typing import Optional
from collections import defaultdict
import threading

logger = logging.getLogger("shizoai_gateway")

@dataclass
class RequestMetrics:
    """Metrics für einen Request."""
    method: str
    path: str
    status_code: int
    duration_ms: float
    timestamp: float = field(default_factory=time.time)

@dataclass
class AggregatedMetrics:
    """Aggregierte Metriken."""
    total_requests: int = 0
    total_errors: int = 0
    total_duration_ms: float = 0.0
    avg_duration_ms: float = 0.0
    min_duration_ms: float = 0.0
    max_duration_ms: float = 0.0
    by_endpoint: dict = field(default_factory=dict)
    by_status: dict = field(default_factory=dict)

class MetricsCollector:
    """
    Thread-Safe Metrics Collector.
    
    Sammelt:
    - Request Counts
    - Response Times
    - Error Rates
    - Endpunkt-spezifische Metriken
    
    Für Production: OpenTelemetry oder Prometheus.
    """
    
    def __init__(self):
        self._requests: list[RequestMetrics] = []
        self._lock = threading.Lock()
        self._start_time = time.time()
        self._requests_since_start = 0
        self._errors_since_start = 0
        self._by_endpoint: dict = defaultdict(lambda: {"count": 0, "total_ms": 0, "errors": 0})
        self._by_status: dict = defaultdict(int)
        
    def record_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float
    ):
        """Record a request."""
        with self._lock:
            metrics = RequestMetrics(
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=duration_ms
            )
            self._requests.append(metrics)
            
            # Aggregate
            self._requests_since_start += 1
            if status_code >= 400:
                self._errors_since_start += 1
            
            self._by_endpoint[path]["count"] += 1
            self._by_endpoint[path]["total_ms"] += duration_ms
            if status_code >= 400:
                self._by_endpoint[path]["errors"] += 1
            
            self._by_status[status_code] += 1
            
            # Keep last 1000 requests only
            if len(self._requests) > 1000:
                self._requests = self._requests[-500:]
    
    def get_summary(self) -> AggregatedMetrics:
        """Get aggregated metrics."""
        with self._lock:
            if not self._requests:
                return AggregatedMetrics()
            
            total = self._requests_since_start
            errors = self._errors_since_start
            durations = [r.duration_ms for r in self._requests]
            
            return AggregatedMetrics(
                total_requests=total,
                total_errors=errors,
                total_duration_ms=sum(durations),
                avg_duration_ms=sum(durations) / len(durations) if durations else 0,
                min_duration_ms=min(durations) if durations else 0,
                max_duration_ms=max(durations) if durations else 0,
                by_endpoint=dict(self._by_endpoint),
                by_status=dict(self._by_status)
            )
    
    def get_uptime_seconds(self) -> float:
        """Get uptime in seconds."""
        return time.time() - self._start_time
    
    def reset(self):
        """Reset all metrics."""
        with self._lock:
            self._requests.clear()
            self._requests_since_start = 0
            self._errors_since_start = 0
            self._by_endpoint.clear()
            self._by_status.clear()
            self._start_time = time.time()


# ── Global Instance ──
_metrics_collector: Optional[MetricsCollector] = None

def get_metrics() -> MetricsCollector:
    """Get the global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
        logger.info("📊 Metrics Collector initialisiert")
    return _metrics_collector
