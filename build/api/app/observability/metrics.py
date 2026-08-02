"""
Prometheus Metrics (Phase 14, 2026-07-06)
==========================================
Application metrics for Prometheus scraping.

Exposed via /metrics/prometheus (text exposition format).

Metrics:
- shizoai_crud_total{entity, operation, status} — CRUD operation counter
- shizoai_crud_duration_seconds{entity, operation} — CRUD latency histogram
- shizoai_kickoff_total{status} — kickoff lifecycle counter
- shizoai_kickoff_duration_seconds — kickoff execution time histogram
- shizoai_kickoff_tokens_total{kind, model} — token usage
- shizoai_active_kickoffs — gauge of currently running kickoffs
- shizoai_http_requests_total{method, path, status} — HTTP request counter
- shizoai_http_request_duration_seconds — HTTP latency

Usage in routers:
    from app.observability.metrics import crud_total, crud_duration
    with crud_duration.labels(entity="crew", operation="create").time():
        ...  # do the CRUD op
    crud_total.labels(entity="crew", operation="create", status="ok").inc()
"""
from __future__ import annotations

from prometheus_client import (
    Counter, Histogram, Gauge, Summary,
    CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST,
)
import time

# ── Custom registry so we don't conflict with default collectors ──
REGISTRY = CollectorRegistry(auto_describe=True)


# ── CRUD Operations ──
crud_total = Counter(
    "shizoai_crud_total",
    "Total CRUD operations performed.",
    labelnames=("entity", "operation", "status"),
    registry=REGISTRY,
)

crud_duration = Histogram(
    "shizoai_crud_duration_seconds",
    "CRUD operation latency in seconds.",
    labelnames=("entity", "operation"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=REGISTRY,
)


# ── Kickoff Lifecycle ──
kickoff_total = Counter(
    "shizoai_kickoff_total",
    "Total kickoffs by terminal status (started, completed, failed, stopped, paused, resumed).",
    labelnames=("status",),
    registry=REGISTRY,
)

kickoff_duration = Histogram(
    "shizoai_kickoff_duration_seconds",
    "Crew execution time in seconds (from start to terminal status).",
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0, 7200.0),
    registry=REGISTRY,
)

kickoff_tokens = Counter(
    "shizoai_kickoff_tokens_total",
    "Total LLM tokens used (prompt + completion).",
    labelnames=("kind", "model"),  # kind: prompt | completion
    registry=REGISTRY,
)

kickoff_cost = Counter(
    "shizoai_kickoff_cost_usd_total",
    "Total estimated cost in USD.",
    labelnames=("model",),
    registry=REGISTRY,
)

active_kickoffs = Gauge(
    "shizoai_active_kickoffs",
    "Number of currently running kickoffs.",
    registry=REGISTRY,
)


# ── HTTP (set by middleware) ──
http_requests_total = Counter(
    "shizoai_http_requests_total",
    "Total HTTP requests.",
    labelnames=("method", "path", "status"),
    registry=REGISTRY,
)

http_request_duration = Histogram(
    "shizoai_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    labelnames=("method", "path"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=REGISTRY,
)


# ── LLM usage events (mirrors DB llm_usage_events for Prometheus) ──
llm_requests = Counter(
    "shizoai_llm_requests_total",
    "Total LLM API calls.",
    labelnames=("provider", "model", "status"),
    registry=REGISTRY,
)


# ── Auth (login + OIDC) ──
auth_total = Counter(
    "shizoai_auth_total",
    "Auth events.",
    labelnames=("method", "status"),  # method: login | oidc_start | oidc_callback, status: ok | fail
    registry=REGISTRY,
)


# ── Helpers ──

def render_metrics() -> tuple[bytes, str]:
    """Render Prometheus exposition format. Returns (body, content_type)."""
    return generate_latest(REGISTRY), CONTENT_TYPE_LATEST


class crud_timer:
    """Context manager for timing + counting CRUD operations.

    Usage:
        with crud_timer(entity="crew", operation="create") as t:
            ...  # do work
            t.set_status("ok")  # or "fail" on exception
    """
    def __init__(self, entity: str, operation: str):
        self.entity = entity
        self.operation = operation
        self._status = "ok"
        self._start = None

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self._status = "fail"
        crud_total.labels(
            entity=self.entity,
            operation=self.operation,
            status=self._status,
        ).inc()
        crud_duration.labels(
            entity=self.entity,
            operation=self.operation,
        ).observe(time.perf_counter() - self._start)
        return False  # don't suppress exception

    def set_status(self, status: str):
        """Override status (e.g. 'forbidden', 'not_found')."""
        self._status = status


__all__ = [
    "REGISTRY",
    "crud_total", "crud_duration", "crud_timer",
    "kickoff_total", "kickoff_duration", "kickoff_tokens", "kickoff_cost",
    "active_kickoffs",
    "http_requests_total", "http_request_duration",
    "llm_requests", "auth_total",
    "render_metrics",
]