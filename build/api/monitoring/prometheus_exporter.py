"""Prometheus text exposition for ShizoAI/Shizopi runtime metrics."""
from __future__ import annotations

import math
import re
from typing import Any

from monitoring.metrics import get_metrics

_LABEL_SAFE_RE = re.compile(r"[^a-zA-Z0-9_:]")


def _metric_name(value: Any) -> str:
    text = str(value or "unknown")
    text = _LABEL_SAFE_RE.sub("_", text).strip("_")
    return text or "unknown"


def _label_value(value: Any) -> str:
    text = str(value or "unknown")
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _num(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.0
    if math.isinf(number) or math.isnan(number):
        number = 0.0
    if number.is_integer():
        return str(int(number))
    return f"{number:.6f}".rstrip("0").rstrip(".")


def render_prometheus_metrics() -> str:
    """Render current in-process request metrics in Prometheus text format."""
    collector = get_metrics()
    summary = collector.get_summary()
    uptime = collector.get_uptime_seconds()
    error_rate = summary.total_errors / summary.total_requests if summary.total_requests else 0

    lines: list[str] = [
        "# HELP shizoai_uptime_seconds ShizoAI/Shizopi API process uptime in seconds.",
        "# TYPE shizoai_uptime_seconds gauge",
        f"shizoai_uptime_seconds {_num(uptime)}",
        "# HELP shizoai_requests_total Total HTTP requests handled by ShizoAI/Shizopi.",
        "# TYPE shizoai_requests_total counter",
        f"shizoai_requests_total {_num(summary.total_requests)}",
        "# HELP shizoai_errors_total Total HTTP responses with status >= 400.",
        "# TYPE shizoai_errors_total counter",
        f"shizoai_errors_total {_num(summary.total_errors)}",
        "# HELP shizoai_error_rate Ratio of error responses to all responses.",
        "# TYPE shizoai_error_rate gauge",
        f"shizoai_error_rate {_num(error_rate)}",
        "# HELP shizoai_request_duration_ms HTTP request duration summary in milliseconds.",
        "# TYPE shizoai_request_duration_ms gauge",
        f'shizoai_request_duration_ms{{stat="avg"}} {_num(summary.avg_duration_ms)}',
        f'shizoai_request_duration_ms{{stat="min"}} {_num(summary.min_duration_ms)}',
        f'shizoai_request_duration_ms{{stat="max"}} {_num(summary.max_duration_ms)}',
        "# HELP shizoai_endpoint_requests_total HTTP requests by endpoint path.",
        "# TYPE shizoai_endpoint_requests_total counter",
    ]

    for endpoint, data in sorted(summary.by_endpoint.items()):
        if not isinstance(data, dict):
            continue
        path = _label_value(endpoint)
        lines.append(f'shizoai_endpoint_requests_total{{path="{path}"}} {_num(data.get("count", 0))}')
        lines.append(f'shizoai_endpoint_errors_total{{path="{path}"}} {_num(data.get("errors", 0))}')
        count = float(data.get("count", 0) or 0)
        total_ms = float(data.get("total_ms", 0) or 0)
        avg_ms = total_ms / count if count else 0
        lines.append(f'shizoai_endpoint_latency_avg_ms{{path="{path}"}} {_num(avg_ms)}')

    lines.extend([
        "# HELP shizoai_status_responses_total HTTP responses by status code.",
        "# TYPE shizoai_status_responses_total counter",
    ])
    for status_code, count in sorted(summary.by_status.items(), key=lambda item: str(item[0])):
        code = _label_value(status_code)
        lines.append(f'shizoai_status_responses_total{{status="{code}"}} {_num(count)}')

    return "\n".join(lines) + "\n"


__all__ = ["render_prometheus_metrics"]
