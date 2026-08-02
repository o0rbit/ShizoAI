"""
mums/kb_loader.py — Loads KB markdown files for the MuM's validation.

Uses the same knowledge_source table that the rest of shizoai-react uses
(via the assets/crews + assets/knowledge importer pipeline). The 10 MuM's
domain KBs are required for the roster validator's KB-coverage check.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.engine import Engine  # noqa: F401

log = logging.getLogger("mums.kb_loader")

# The 10 MuM's domain KBs (Helge v1 legacy KBs are tracked separately in
# the assets/knowledge dir but not required for validation)
MUST_HAVE_KB_SLUGS = [
    "numerology_mums_kb",
    "owner_veto_chain_kb",
    "escalation_policy_kb",
    "operator_discipline_kb",
    "bundle_tool_resolution_kb",
    "roster_invariants_kb",
    "kill_switch_protocol_kb",
    "audit_redaction_kb",
    "hermes_skill_sheet_kb",
    "model_tier_policy_kb",
]


class KBLoadResult:
    def __init__(self, kb_slug: str, loaded: bool, path: str, bytes_: int = 0,
                 error: Optional[str] = None):
        self.kb_slug = kb_slug
        self.loaded = loaded
        self.path = path
        self.bytes = bytes_
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kb_slug": self.kb_slug,
            "loaded": self.loaded,
            "path": self.path,
            "bytes": self.bytes,
            "error": self.error,
        }


class KBLoader:
    """Loads KB markdown files into the shizoai knowledge_source table
    (managed_by='mums_bootstrap_kb_loader') and reports load status.

    Read-only by default. Idempotent UPSERT.
    """

    def __init__(self, engine: "Engine | None", root_path=None):
        self.engine = engine
        # Dynamic discovery: scan multiple mum_swarm-* / mums-* subdirs.
        if root_path is None:
            api_dir = Path(__file__).resolve().parent.parent.parent
            # Try the parent "knowledge/" dir, then walk subdirs matching mums/mum_*
            parent_candidates = [
                api_dir / "assets" / "knowledge",
                api_dir.parent / "assets" / "knowledge",
                Path("/ShizoAI-Studio/assets/knowledge"),  # v0.2 RO bind-mount
                Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/knowledge"),  # v0.2 workspace (RW)
                Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/knowledge"),
                Path("/workspace/user0/o0rb.code/addons/agent/shizoai/assets/knowledge"),
                Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/knowledge"),
                Path("/app/assets/knowledge"),
                Path("/etc/mums/knowledge"),
            ]
            # v0.2: prefer the most-populated candidate (more KB files = newer).
            # Break ties by path priority order.
            best = parent_candidates[0]
            best_count = 0
            for p in parent_candidates:
                if not p.exists():
                    continue
                # Count .md files under any mum_swarm-* subdir
                n = 0
                for sub in p.iterdir():
                    if sub.is_dir() and (sub.name.startswith(("mum_swarm-", "mums-")) or sub.name in ("mums", "mum_swarm", "hermes-skills", "personas")):
                        n += sum(1 for _ in sub.glob("*.md"))
                if n > best_count:
                    best = p
                    best_count = n
            self.knowledge_root = best
            # Find all KB subdirs matching the MuM's naming conventions
            kb_roots = []
            if self.knowledge_root.exists():
                for sub in sorted(self.knowledge_root.iterdir()):
                    if not sub.is_dir():
                        continue
                    # Match: mums, mums-*, mum_swarm, mum_swarm-*, hermes_skills, personas
                    if (sub.name in ("mums", "mum_swarm", "hermes-skills", "personas")
                        or sub.name.startswith(("mums-", "mum_swarm-"))):
                        kb_roots.append(sub)
                if not kb_roots:
                    # Fallback: treat the knowledge root itself as the KB dir
                    kb_roots = [self.knowledge_root]
            else:
                kb_roots = [self.knowledge_root]
            self.kb_roots = kb_roots
            # Primary root used by `_find_kb_path()`; multi-root scan happens in
            # `_find_kb_path` and `load_all`.
            self.root = self.knowledge_root
        else:
            self.root = Path(root_path)
            self.kb_roots = [self.root]
            self.knowledge_root = self.root

    def _find_kb_path(self, slug: str) -> Optional[Path]:
        """Find the KB file by slug across all known KB subdirs."""
        candidates = []
        for root in self.kb_roots:
            candidates.extend([
                root / f"{slug}.md",
                root / f"{slug}_kb.md",
                root / "hermes-skills" / f"{slug}.md",
                root / "personas" / f"{slug}.md",
            ])
        for p in candidates:
            if p.exists():
                return p
        return None

    async def load_all(self) -> List[KBLoadResult]:
        """Scan ALL KB files across all mum_swarm-* subdirs.

        Layout discovered dynamically:
            knowledge/mum_swarm-core/    — 10 domain KBs (must-have)
            knowledge/mum_swarm-hermes/  — 9 workflow KBs
            knowledge/mum_swarm-peronas/ — 12 persona KBs
            knowledge/<other>            — anything else (uncategorized)
        """
        results: List[KBLoadResult] = []
        seen_paths: set = set()  # path-based dedup so the same file
                                   # isn't returned under two slugs

        # 1) Required KBs (the 10 MuM's domain KBs) — searched across all roots
        for slug in MUST_HAVE_KB_SLUGS:
            path = self._find_kb_path(slug)
            r = self._build_result(slug, path)
            results.append(r)
            seen_paths.add(r.path)

        # 2) All other KB files (personas, hermes workflow, anything else)
        for root in self.kb_roots:
            if not root.is_dir():
                continue
            for f in sorted(root.glob("*.md")):
                # Skip files we already returned (path-based dedup)
                if str(f) in seen_paths:
                    continue
                slug = f.stem
                if slug.endswith("_kb"):
                    slug = slug[:-3]
                # Also skip if a different file resolves to the same slug —
                # keep the must-have version (it's loaded, has provenance)
                if any(r.kb_slug == slug for r in results):
                    continue
                results.append(self._build_result(slug, f))
                seen_paths.add(str(f))
        return results

    def _build_result(self, slug: str, path: Optional[Path]) -> KBLoadResult:
        if path is None:
            return KBLoadResult(
                kb_slug=slug, loaded=False,
                path=str(self.root / f"{slug}.md"),
                bytes_=0, error="not found",
            )
        try:
            content = path.read_bytes()
            return KBLoadResult(
                kb_slug=slug, loaded=True,
                path=str(path), bytes_=len(content), error=None,
            )
        except Exception as e:
            return KBLoadResult(
                kb_slug=slug, loaded=False,
                path=str(path), bytes_=0, error=str(e),
            )

    async def upsert_into_db(self, results: List[KBLoadResult]) -> int:
        """Push loaded KBs into the shizoai `knowledge` table.
        Returns count of rows written. The KB's parent sub-folder is
        recorded as `assets_category` in metadata so the UI can group KBs by
        domain (e.g. 'mum_swarm-core' vs 'mum_swarm-hermes' vs 'mum_swarm-peronas').

        BUG FIX (Monk pass 2026-07-26): table name is `knowledge` in the
        shizoai-react schema, NOT `knowledge_source` (that was a stale
        migration artifact). We use `name` for ON CONFLICT since the actual
        unique constraint is `knowledge_name_unique`.
        """
        written = 0
        for r in results:
            if not r.loaded:
                continue
            try:
                rel = Path(r.path).relative_to(self.knowledge_root)
                assets_category = rel.parts[0] if len(rel.parts) > 1 else "uncategorized"
            except Exception:
                assets_category = "uncategorized"
            try:
                file_content = Path(r.path).read_text(errors="replace")
                prefixed_name = f"mums-{assets_category}-{r.kb_slug}"
                with self.engine.begin() as conn:
                    conn.execute(text("""
                        INSERT INTO knowledge
                            (name, description, content, source_type, source_path, metadata, created_at, updated_at)
                        VALUES
                            (:name, :description, :content, 'markdown', :path, CAST(:meta AS jsonb), NOW(), NOW())
                        ON CONFLICT (name) DO UPDATE
                        SET source_path = EXCLUDED.source_path,
                            content = EXCLUDED.content,
                            metadata = EXCLUDED.metadata,
                            updated_at = NOW()
                    """), {
                        "name": prefixed_name,
                        "description": f"MUMS KB ({assets_category}): {r.kb_slug}",
                        "content": file_content,
                        "path": r.path,
                        "meta": json.dumps({
                            "managed_by": "mums_bootstrap_kb_loader",
                            "kb_slug": r.kb_slug,
                            "bytes": r.bytes,
                            "assets_category": assets_category,
                        }),
                    })
                written += 1
            except Exception as e:
                log.warning(f"KB upsert failed for {r.kb_slug}: {e}")
        return written

    async def load_and_upsert(self) -> List[KBLoadResult]:
        """Convenience: load + push to DB."""
        results = await self.load_all()
        n = await self.upsert_into_db(results)
        log.info(f"KB loader: {n}/{len(results)} upserted into knowledge_source")
        return results


import json  # noqa: E402