"""Best-effort startup sync with the o0rb Grafana/Prometheus stack.

This module intentionally uses Docker mesh aliases (grafana/prometheus) and never
host ports. It is safe when the Grafana stack is absent: startup continues and
only logs the disconnected state.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from typing import Any

logger = logging.getLogger("shizoai_gateway")

DEFAULT_GRAFANA_URL = "http://grafana:3000"
DEFAULT_PROMETHEUS_URL = "http://prometheus:9090"


@dataclass
class GrafanaSyncStatus:
    grafana_url: str
    prometheus_url: str
    grafana_reachable: bool = False
    prometheus_reachable: bool = False
    dashboard_sync_enabled: bool = False
    dashboard_synced: bool = False
    message: str = "not checked"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _urlopen_json(url: str, timeout: float = 2.0) -> tuple[bool, dict[str, Any] | str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            try:
                return True, json.loads(body) if body else {}
            except json.JSONDecodeError:
                return True, body
    except Exception as exc:  # noqa: BLE001 - best-effort status probe
        return False, str(exc)


def _dashboard_payload() -> dict[str, Any]:
    """Small provisioned dashboard for the built-in ShizoAI Prometheus metrics."""
    return {
        "dashboard": {
            "uid": "shizoai-runtime",
            "title": "ShizoAI Runtime",
            "tags": ["shizoai", "o0rb", "auto-sync"],
            "timezone": "browser",
            "schemaVersion": 39,
            "version": 1,
            "refresh": "15s",
            "panels": [
                {
                    "id": 1,
                    "type": "stat",
                    "title": "Requests",
                    "gridPos": {"h": 4, "w": 6, "x": 0, "y": 0},
                    "targets": [{"expr": "shizoai_requests_total", "refId": "A"}],
                },
                {
                    "id": 2,
                    "type": "stat",
                    "title": "Errors",
                    "gridPos": {"h": 4, "w": 6, "x": 6, "y": 0},
                    "targets": [{"expr": "shizoai_errors_total", "refId": "A"}],
                },
                {
                    "id": 3,
                    "type": "timeseries",
                    "title": "Request Latency Avg (ms)",
                    "gridPos": {"h": 8, "w": 12, "x": 0, "y": 4},
                    "targets": [{"expr": "shizoai_request_duration_ms{stat=\"avg\"}", "refId": "A"}],
                },
                {
                    "id": 4,
                    "type": "timeseries",
                    "title": "Requests by Endpoint",
                    "gridPos": {"h": 8, "w": 12, "x": 12, "y": 4},
                    "targets": [{"expr": "shizoai_endpoint_requests_total", "legendFormat": "{{path}}", "refId": "A"}],
                },
            ],
        },
        "overwrite": True,
        "message": "Auto-synced by ShizoAI startup",
    }


def _grafana_auth_header() -> str | None:
    token = os.getenv("SHIZOAI_GRAFANA_API_TOKEN") or os.getenv("GRAFANA_API_TOKEN")
    if token:
        return "Bearer " + token

    user = os.getenv("SHIZOAI_GRAFANA_USER") or os.getenv("GRAFANA_ADMIN_USER")
    password = os.getenv("SHIZOAI_GRAFANA_PASSWORD") or os.getenv("GRAFANA_ADMIN_PASSWORD")
    if user and password:
        raw = f"{user}:{password}".encode("utf-8")
        return "Basic " + base64.b64encode(raw).decode("ascii")
    return None


def _sync_dashboard(grafana_url: str) -> tuple[bool, str]:
    auth_header = _grafana_auth_header()
    if not auth_header:
        return False, "Grafana reachable; dashboard API sync skipped (no API token/admin credentials in env)."

    payload = json.dumps(_dashboard_payload()).encode("utf-8")
    request = urllib.request.Request(
        grafana_url.rstrip("/") + "/api/dashboards/db",
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": auth_header,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=5.0) as response:
            body = response.read().decode("utf-8", errors="replace")
            return 200 <= response.status < 300, body or f"HTTP {response.status}"
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return False, f"HTTP {exc.code}: {body}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def sync_grafana_startup() -> GrafanaSyncStatus:
    """Probe Prometheus/Grafana and optionally install/update dashboard."""
    grafana_url = os.getenv("SHIZOAI_GRAFANA_URL", DEFAULT_GRAFANA_URL).rstrip("/")
    prometheus_url = os.getenv("SHIZOAI_PROMETHEUS_URL", DEFAULT_PROMETHEUS_URL).rstrip("/")
    sync_enabled = os.getenv("SHIZOAI_GRAFANA_DASHBOARD_SYNC", "true").lower() in {"1", "true", "yes", "on"}

    status = GrafanaSyncStatus(
        grafana_url=grafana_url,
        prometheus_url=prometheus_url,
        dashboard_sync_enabled=sync_enabled,
    )

    status.grafana_reachable, grafana_body = _urlopen_json(grafana_url + "/api/health")
    status.prometheus_reachable, prometheus_body = _urlopen_json(prometheus_url + "/-/ready")

    parts = []
    parts.append("Grafana OK" if status.grafana_reachable else f"Grafana unavailable: {grafana_body}")
    parts.append("Prometheus OK" if status.prometheus_reachable else f"Prometheus unavailable: {prometheus_body}")

    if sync_enabled and status.grafana_reachable:
        status.dashboard_synced, sync_msg = _sync_dashboard(grafana_url)
        parts.append("Dashboard synced" if status.dashboard_synced else sync_msg)

    status.message = " | ".join(parts)
    logger.info("📈 Grafana sync: %s", status.message)
    return status


__all__ = ["GrafanaSyncStatus", "sync_grafana_startup"]
