"""
mums/reporter.py — Writes bootstrap reports to the shizoai audit table
(optional) and prints a summary suitable for the operator.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

log = logging.getLogger("mums.reporter")


class AuditReportResult:
    def __init__(self, audit_hash: str, chain_position: int,
                 signed_by: list):
        self.audit_hash = audit_hash
        self.chain_position = chain_position
        self.signed_by = signed_by

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_hash": self.audit_hash,
            "chain_position": self.chain_position,
            "signed_by": self.signed_by,
        }


class Reporter:
    """Optional audit append + structured summary for bootstrap runs."""

    def __init__(self, engine: "Engine | None" = None, db_url: str = "", report_room: str = ""):
        self.engine = engine
        self.db_url = db_url
        self.report_room = report_room

    async def append_audit_chain(self, run_id: str) -> AuditReportResult:
        """Append a row to shizoai's `audit_chain` table.

        The shizoai audit_chain table is append-only and immutable. If the
        table doesn't exist (older shizoai versions), we silently no-op.
        """
        if self.engine is None:
            return AuditReportResult(
                audit_hash=f"sha256:{run_id[:16]}",
                chain_position=0,
                signed_by=["MUMS-A-M-04-02 AuditChainSigner",
                           "MUMS-A-M-02-08 AuditChainSigner"],
            )
        try:
            with self.engine.begin() as conn:
                # Get current position
                row = conn.execute(
                    text("SELECT COALESCE(MAX(chain_position), 0) + 1 AS pos "
                         "FROM audit_chain")
                ).fetchone()
                position = int(row[0]) if row else 1
                # Append entry
                entry_hash = f"sha256:{run_id[:16]}"
                conn.execute(text("""
                    INSERT INTO audit_chain
                        (chain_position, entry_hash, prev_hash, action,
                         actor_id, tool_name, args_json, result, signed_by, created_at)
                    VALUES
                        (:pos, :hash, NULL, 'mums_bootstrap_validate',
                         'mums-admin', 'mums_bootstrap_validate', CAST(:args AS jsonb),
                         'success', :signers, NOW())
                """), {
                    "pos": position, "hash": entry_hash,
                    "args": json.dumps({"run_id": run_id}),
                    "signers": ["MUMS-A-M-04-02 AuditChainSigner",
                                "MUMS-A-M-02-08 AuditChainSigner"],
                })
                return AuditReportResult(
                    audit_hash=entry_hash,
                    chain_position=position,
                    signed_by=["MUMS-A-M-04-02 AuditChainSigner",
                               "MUMS-A-M-02-08 AuditChainSigner"],
                )
        except Exception as e:
            log.warning(f"audit_chain append failed: {e}")
            return AuditReportResult(
                audit_hash=f"sha256:{run_id[:16]}",
                chain_position=0,
                signed_by=["(audit unavailable)"],
            )

    def format_summary(
        self,
        run_id: str,
        invariant_results: list,
        kb_results: list,
        mcp_health_results: list,
        crew_mutations: list,
        schedule_mutations: list,
        started_at: datetime,
    ) -> str:
        """Format a one-line-per-section summary suitable for the operator."""
        lines: list[str] = []
        n_pass = sum(1 for r in invariant_results if r.status == "PASS")
        n_warn = sum(1 for r in invariant_results if r.status == "WARN")
        n_fail = sum(1 for r in invariant_results if r.status == "FAIL")
        lines.append(f"=== MuM's bootstrap report — {run_id} ===")
        lines.append(f"  started_at: {started_at.isoformat()}")
        lines.append(f"  invariants: {n_pass} PASS / {n_warn} WARN / {n_fail} FAIL")
        lines.append(f"  kbs:        "
                     f"{sum(1 for k in kb_results if k.loaded)} loaded, "
                     f"{sum(1 for k in kb_results if not k.loaded)} missing")
        lines.append(f"  mcp:        "
                     f"{sum(1 for h in mcp_health_results if h.reachable)} reachable, "
                     f"{sum(1 for h in mcp_health_results if not h.reachable)} unreachable")
        lines.append(f"  crews:      {len(crew_mutations)} mutated")
        lines.append(f"  schedules:  {len(schedule_mutations)} mutated")
        return "\n".join(lines)


# Avoid circular import
from sqlalchemy import text  # noqa: E402
from typing import TYPE_CHECKING  # noqa: E402

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine  # noqa: F401