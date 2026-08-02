#!/usr/bin/env python3
"""Idempotent Markdown sync from assets/knowledge into React's typed table."""
from __future__ import annotations
import hashlib, json, logging, os
from pathlib import Path
from typing import Optional
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
logger = logging.getLogger("import_knowledge")
MANAGED_BY = "assets_knowledge_importer"
CANDIDATE_DIRS = (
    # /tmp/asset_overlay/knowledge is the hotfix-writable copy staged by
    # the build-mount; the legacy read-only mounts at /ShizoAI-Studio/assets/knowledge
    # are usually empty in sandbox setups where the ASSETS_BASE host path
    # doesn't exist, so prefer the overlay.
    "/tmp/asset_overlay/knowledge",
    "/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/knowledge",
    "/ShizoAI-Studio/assets/knowledge", "/ShizoAI-Studio/knowledge_assets", "assets/knowledge",
    # Bug #133 fix: also scan awesome-resources for any nested knowledge/*.md
    # files — these are the per-crew example knowledge files from the git repos.
    "/opt/staging/awesome-resources",
    "/tmp/awesome-resources",
)

def resolve_assets_dir() -> Optional[Path]:
    """Backward-compat: returns FIRST existing dir."""
    bases = resolve_assets_dirs()
    return bases[0] if bases else None


def resolve_assets_dirs() -> list[Path]:
    """Bug #133 fix: return ALL existing dirs (not just first).

    The knowledge importer should scan every directory that may contain
    .md files, including the awesome-resources git repos. Earlier versions
    returned only the first existing directory, silently missing all other
    knowledge sources.
    """
    override = os.getenv("ASSETS_KNOWLEDGE_DIR", "").strip()
    candidates = (override, *CANDIDATE_DIRS) if override else CANDIDATE_DIRS
    return [Path(value) for value in candidates if value and Path(value).is_dir()]

def _title(path: Path, base: Path = None) -> str:
    """Bug #134 fix: use parent directory + stem for unique titles.

    Multiple README.md files would all map to "Readme" and violate the
    knowledge_name_unique constraint. Use a parent_dir + stem combo so
    each .md gets a unique title even if filenames repeat across dirs.
    """
    if base is not None:
        try:
            rel = path.relative_to(base)
            parts = list(rel.parts)
            if len(parts) > 1:
                # use first dir + stem for title
                return f"{parts[0]}/{path.stem}".replace("_", " ").replace("-", " ").strip().title()
        except ValueError:
            pass
    return path.stem.replace("_", " ").replace("-", " ").strip().title()

def main() -> dict[str, int]:
    bases = resolve_assets_dirs()
    counts = {"created": 0, "updated": 0, "deleted": 0, "unchanged": 0, "errors": 0}
    if not bases:
        logger.warning("No assets/knowledge directory found")
        return counts
    from session_manager import engine
    # Bug #133 fix: scan ALL candidate dirs (not just first).
    # Per-dir relative paths stay scoped, but a per-base source_path ensures
    # unique keys across the union.
    files: list[tuple[Path, Path]] = []  # (path, base_dir) pairs
    for base in bases:
        for path in base.rglob("*.md"):
            if path.is_file():
                files.append((path, base))
    # Dedupe by absolute path (some awesome-resources knowledge dirs may
    # be the same filesystem via /tmp + /opt bind mounts).
    seen_abs: set[str] = set()
    deduped_files: list[tuple[Path, Path]] = []
    for path, base in files:
        ap = str(path.resolve())
        if ap not in seen_abs:
            seen_abs.add(ap)
            deduped_files.append((path, base))
    files = sorted(deduped_files)
    seen: set[str] = set()
    # Bug #135 fix: use raw connect() with per-statement transaction so
    # an IntegrityError on one row doesn't poison the whole transaction.
    # Bug #218-3: AUTOCOMMIT isolation so per-statement transactions in this script
    # never collide with the connection-wide autobegin that engine.connect() starts
    # on SQLAlchemy 2.x. The outer loop never relied on cross-statement atomicity
    # (each INSERT/UPDATE/DELETE is its own commit via the explicit trans = conn.begin()).
    conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
    rows = conn.execute(text("SELECT id, source_path, metadata FROM knowledge WHERE user_id IS NULL")).mappings().all()
    managed = {row["source_path"]: row for row in rows if (row["metadata"] or {}).get("managed_by") == MANAGED_BY}
    # Bug #136 fix: migrate old source_paths (just "rel") to namespaced form.
    # Previous versions stored source_path = "mum_swarm-hermes/foo.md"; current
    # version stores "assets_knowledge/mum_swarm-hermes/foo.md". The DELETE
    # logic below would otherwise remove ALL old entries on first scan.
    # IDEMPOTENT: only migrate if the target source_path doesn't already exist.
    to_migrate = [(sp, row) for sp, row in list(managed.items()) if "/" not in sp]
    for sp, row in to_migrate:
        new_sp = f"{row['metadata'].get('category', 'legacy')}/{sp}"
        # Skip if the target path is already managed (idempotent: don't migrate twice)
        if new_sp in managed:
            continue
        try:
            # AUTOCOMMIT mode → no commit()/rollback() needed.
            conn.execute(text("UPDATE knowledge SET source_path=:new WHERE id=:id"),
                         {"new": new_sp, "id": row["id"]})
            managed[new_sp] = row
            del managed[sp]
        except Exception:
            pass
    # Bug #218-2: REMOVED — this migration was buggy and caused 103 entries to
    # be deleted on every restart by renaming paths like "knowledge/foo.md" to
    # "knowledge/knowledge/foo.md" (which then no longer matched the seen set).
    # The legacy_aliases condition `not sp.startswith(f"knowledge/{parts[1]}/")`
    # was true for ALL "knowledge/foo.md" paths because of missing trailing slash,
    # causing the migration to rename every valid path to an invalid form.
    #
    # Idempotency is now handled by Bug #219 (skip duplicates in main loop)
    # and the `if new_sp in managed` check in the Bug #136 migration above.
    for path, base in files:
        try:
            rel = path.relative_to(base).as_posix()
            # Namespace path with base_dir name to keep keys unique when
            # the same .md exists in /tmp and /opt mounts.
            namespaced = f"{base.name}/{rel}"
            # Bug #219 fix: if we've already processed this namespaced path
            # in a previous iteration (e.g. /opt/.../foo.md and /tmp/.../foo.md
            # both have namespaced="awesome-resources/foo.md"), skip the duplicate
            # to avoid double-counting and double-INSERT attempts.
            if namespaced in seen:
                continue
            seen.add(namespaced)
            content = path.read_text(encoding="utf-8", errors="replace")
            digest = hashlib.sha256(content.encode()).hexdigest()
            # category: prefer subdir name (e.g. mum_swarm-hermes), else base.name
            parts = Path(rel).parts
            if len(parts) > 1:
                category = parts[0]
            else:
                category = base.name
            rel_for_meta = parts[1:] if len(parts) >= 2 else []
            if len(parts) >= 3:
                _collection = parts[0]; _subfolder = "/".join(parts[1:-1])
            elif len(parts) == 2:
                _collection = parts[0]; _subfolder = ""
            else:
                _collection = "uncategorized"; _subfolder = ""
            metadata = {"managed_by": MANAGED_BY, "assets_source_path": namespaced, "category": category, "sha256": digest, "collection": _collection, "subfolder": _subfolder}
            current = managed.get(namespaced)
            # Bug #218: also force UPDATE if collection/subfolder keys missing from current metadata
            cur_meta = (current["metadata"] or {}) if current else {}
            if current and cur_meta.get("sha256") == digest and "collection" in cur_meta and "subfolder" in cur_meta:
                counts["unchanged"] += 1; continue
            params = {"name": _title(path, base), "description": f"Auto-imported Markdown knowledge ({category})", "content": content, "source_path": namespaced, "metadata": json.dumps(metadata, ensure_ascii=False)}
            if current:
                try:
                    # AUTOCOMMIT mode → no explicit trans = conn.begin() needed.
                    conn.execute(text("""UPDATE knowledge SET name=:name,description=:description,content=:content,source_type='file',source_path=:source_path,metadata=CAST(:metadata AS JSONB),updated_at=CURRENT_TIMESTAMP WHERE id=:id"""), {**params, "id": current["id"]})
                    counts["updated"] += 1
                except Exception as e:
                    logger.warning("UPDATE failed for id=%s: %s", current["id"], e)
                    counts["errors"] += 1
            else:
                try:
                    # AUTOCOMMIT mode → no explicit trans = conn.begin() needed.
                    conn.execute(text("""INSERT INTO knowledge (name,description,content,source_type,source_path,metadata,chunk_size,chunk_overlap,user_id) VALUES (:name,:description,:content,'file',:source_path,CAST(:metadata AS JSONB),1000,200,NULL)"""), params)
                    counts["created"] += 1
                except IntegrityError as e:
                    # Bug #134: duplicate name (knowledge_name_unique) — skip
                    logger.debug("Skip duplicate knowledge %s: %s", params["name"], e)
                    counts["unchanged"] += 1
        except Exception:
            logger.exception("Knowledge import failed for %s", path); counts["errors"] += 1
    for rel, row in managed.items():
        if rel not in seen:
            try:
                # AUTOCOMMIT mode → no explicit trans = conn.begin() needed.
                conn.execute(text("DELETE FROM knowledge WHERE id=:id"), {"id": row["id"]})
            except Exception:
                logger.exception("DELETE failed for knowledge id=%s", row["id"])
            counts["deleted"] += 1
    try:
        conn.close()
    except Exception:
        pass
    logger.info("Knowledge sync from %s: %s", bases, counts)
    return counts

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO); main()
