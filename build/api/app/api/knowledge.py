"""
Knowledge REST Router (Phase 10, 2026-07-06)
=============================================
CRUD for knowledge sources. Stored in typed `knowledge` table.

Phase 10 note: knowledge sources have actual content (text/PDF/etc.).
Chunking is configured via `chunk_size` + `chunk_overlap`.
"""
from __future__ import annotations

import logging
from pathlib import Path
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import Knowledge, KnowledgeCreate, KnowledgeUpdate, CountResponse
from session_manager import (
    create_knowledge, get_knowledge, list_knowledge, delete_knowledge,
)
from app.db.database import get_db_connection
from sqlalchemy import text


def _stringify_datetimes(d: dict) -> dict:
    """Convert datetime fields in a row-dict to ISO strings (Pydantic JSON compat)."""
    for _k in ("created_at", "updated_at", "ingested_at"):
        if _k in d and hasattr(d[_k], "isoformat"):
            d[_k] = d[_k].isoformat()
    return d


logger = logging.getLogger("shizoai.api.knowledge")
router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("", response_model=list[Knowledge], summary="List knowledge sources")
async def list_knowledge_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
):
    return list_knowledge(user_id=user_filter(user), limit=pagination.limit)


@router.post("", response_model=Knowledge, status_code=status.HTTP_201_CREATED, summary="Create knowledge source",
             dependencies=[Depends(rate_limit_write)])
async def create_knowledge_endpoint(
    payload: KnowledgeCreate,
    user: dict = Depends(get_current_user),
):
    # Bug #58: sanitize datetime fields returned by create_knowledge helper.
    # Bug #97: knowledge.name is UNIQUE — catch IntegrityError → 409 instead of 500.
    try:
        result = create_knowledge(user_id=user["id"], **payload.model_dump())
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail=f"Knowledge source with name '{payload.name}' already exists.",
        )
    return _stringify_datetimes(result)


@router.post("/upload", response_model=Knowledge, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit_write)], summary="Import Markdown knowledge")
async def upload_knowledge_markdown(file: UploadFile = File(...), name: str | None = Form(None), collection: str | None = Form(None), user: dict = Depends(get_current_user)):
    filename = file.filename or "knowledge.md"
    if not filename.lower().endswith((".md", ".markdown", ".txt")):
        raise HTTPException(status_code=400, detail="Only Markdown/text files are supported")
    try:
        content = (await file.read()).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="File must be UTF-8") from exc
    title = (name or Path(filename).stem.replace("_", " ").replace("-", " ")).strip()
    metadata = {"import_filename": filename}
    if collection:
        metadata["collection"] = collection
    # Bug #102: create_knowledge returns rows with datetime objects; Pydantic
    # strict mode rejects them. Sanitize via _stringify_datetimes.
    try:
        result = create_knowledge(
            user_id=user["id"], name=title,
            description="Imported Markdown knowledge", content=content,
            source_type="file", source_path=filename, metadata=metadata,
            chunk_size=1000, chunk_overlap=200,
        )
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail=f"Knowledge source with name '{title}' already exists.",
        )
    return _stringify_datetimes(result)


# ── Bulk Import / Export (mirrors Streamlit's pg_knowledge + import_knowledge.py) ──

@router.post("/upload_bulk", summary="Bulk import Markdown knowledge (multiple files)")
async def upload_bulk(files: list[UploadFile] = File(...), user: dict = Depends(get_current_user)):
    """Same logic as /upload but accepts multiple files; used by the Import button.

    P32 (2026-07-20): tag uploads with `collection` and `subfolder` derived from
    the relative path the browser sends (e.g. "team/onboarding/x.md" ->
    collection="team", subfolder="onboarding").
    """
    imported, skipped = [], []
    for upload in files:
        try:
            raw = await upload.read()
            text = raw.decode("utf-8", errors="ignore")
            title = Path(upload.filename or "knowledge.md").stem.replace("_", " ").replace("-", " ").title()
            from app.db.database import get_db_connection
            from sqlalchemy import text
            rel = Path(upload.filename or "knowledge.md")
            rel_parts = rel.parent.parts
            if not rel_parts:
                collection = "general"
                subfolder = ""
            elif len(rel_parts) == 1:
                collection = rel_parts[0]
                subfolder = ""
            else:
                collection = rel_parts[0]
                subfolder = "/".join(rel_parts[1:])
            with get_db_connection() as conn:
                conn.execute(text(
                    """INSERT INTO knowledge(name,description,content,source_type,source_path,metadata,user_id)
                       VALUES (:n,:d,:c,'file',:sp,:m::jsonb,'0')
                       ON CONFLICT(user_id, source_path) WHERE source_path IS NOT NULL
                       DO UPDATE SET content=EXCLUDED.content, description=EXCLUDED.description, updated_at=CURRENT_TIMESTAMP"""),
                    {"n": title[:200], "d": "Bulk-imported Markdown", "c": text[:60000],
                     "sp": upload.filename or "knowledge.md",
                     "m": json.dumps({"managed_by": "ui_bulk_import", "imported_via": "upload_bulk",
                                      "collection": collection, "subfolder": subfolder,
                                      "category": collection})})
                conn.commit()
            imported.append({"file": upload.filename, "name": title, "collection": collection, "subfolder": subfolder})
        except Exception as e:
            skipped.append({"file": upload.filename, "error": str(e)[:200]})
    return {"imported_count": len(imported), "skipped_count": len(skipped), "imported": imported, "skipped": skipped}


@router.get("/export-all", summary="Export all knowledge as Markdown bundle")
async def export_all_knowledge(user: dict = Depends(get_current_user)):
    """Mirrors Streamlit's pg_knowledge export path: every knowledge row → markdown section."""
    from app.db.database import get_db_connection
    from sqlalchemy import text
    with get_db_connection() as conn:
        rows = conn.execute(text("""
            SELECT name, description, content, source_path, source_type
            FROM knowledge WHERE user_id='0' ORDER BY created_at DESC
        """)).mappings().all()
    out = ["# ShizoAI Knowledge Export", "", f"Exported {len(rows)} knowledge sources.", ""]
    for r in rows:
        out += [f"\n\n---\n\n# {r['name']}", "",
                f"**Source:** `{r.get('source_path') or r.get('source_type') or 'manual'}`",
                f"**Description:** {r.get('description') or ''}", "",
                r.get('content') or '', ""]
    return {"markdown": "\n".join(out), "count": len(rows)}


@router.post("/auto_reimport", summary="Re-run auto-import from assets/knowledge/*.md (Streamlit parity)")
async def auto_reimport_knowledge(user: dict = Depends(get_current_user)):
    """Idempotent: scans assets/knowledge/**/*.md and UPSERTs into knowledge table.
    Mirrors the legacy `import_knowledge.py` semantics without depending on the broken
    `my_knowledge_source` import path.

    P32 (2026-07-20): tag every row with both `collection` (top-level grouping)
    and `subfolder` (nested grouping) so the UI's Collection/Subfolder filters work.
    Convention: assets/knowledge/<collection>/<subfolder?>/<file>.md
    - 1-level deep  -> collection=<level1>, subfolder=""
    - 2-level deep  -> collection=<level1>, subfolder=<level2>
    - N-level deep  -> collection=<level1>, subfolder="<rest joined by />"
    """
    from app.db.database import get_db_connection
    from sqlalchemy import text as _t
    import hashlib
    CANDIDATE_DIRS = [
        "/tmp/assets-knowledge",
        "/ShizoAI-Studio/assets/knowledge",
        "/ShizoAI-Studio/knowledge",
        "/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/knowledge",
        "/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/knowledge",
        "/home/shizoai/o0rb.code/addons/agent/shizoai-react/assets/knowledge",
    ]
    base = next((Path(p) for p in CANDIDATE_DIRS if Path(p).is_dir()), None)
    if not base:
        return {"imported": 0, "skipped": 0, "total": 0, "error": "no knowledge assets directory found"}
    files = sorted(base.rglob("*.md"))
    imported = skipped = 0
    items = []
    with get_db_connection() as conn:
        for md in files:
            try:
                text_blob = md.read_text(encoding="utf-8", errors="ignore")
                title = md.stem.replace("_", " ").replace("-", " ").title()[:200]
                desc = ""
                for line in text_blob.splitlines():
                    s = line.strip().lstrip("#").strip()
                    if s and not s.startswith(">"):
                        desc = s[:500]; break
                src = str(md.relative_to(base))
                # P32: derive collection + subfolder from relative path
                rel_parts = md.parent.relative_to(base).parts
                if not rel_parts:
                    collection = "general"
                    subfolder = ""
                elif len(rel_parts) == 1:
                    collection = rel_parts[0]
                    subfolder = ""
                else:
                    collection = rel_parts[0]
                    subfolder = "/".join(rel_parts[1:])
                metadata_dict = {
                    "managed_by": "assets_knowledge_importer",
                    "category": collection,   # legacy alias for old UI
                    "collection": collection,  # P32: canonical collection
                    "subfolder": subfolder,    # P32: nested subfolder
                }
                conn.execute(_t(
                    """INSERT INTO knowledge(name,description,content,source_type,source_path,metadata,user_id)
                       VALUES (:n,:d,:c,'markdown',:sp,CAST(:m AS jsonb),'0')
                       ON CONFLICT(user_id, source_path) WHERE source_path IS NOT NULL DO UPDATE
                       SET content=EXCLUDED.content, description=EXCLUDED.description, metadata=EXCLUDED.metadata, updated_at=CURRENT_TIMESTAMP"""),
                    {"n": title, "d": desc, "c": text_blob[:60000], "sp": src, "m": json.dumps(metadata_dict)})
                imported += 1
                items.append({"file": src, "name": title})
            except Exception as e:
                skipped += 1
        conn.commit()
    return {"imported": imported, "skipped": skipped, "total": len(files), "items": items[:20]}



@router.get("/{knowledge_id}/export", summary="Export knowledge as Markdown")
async def export_knowledge_markdown(knowledge_id: int, user: dict = Depends(get_current_user)):
    item = get_knowledge(knowledge_id)
    if not item:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    ensure_owner(user, item.get("user_id"))
    filename = f"{item['name'].replace(' ', '_')}.md"
    return Response(content=item.get("content") or "", media_type="text/markdown; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/categories", summary="List all knowledge categories (with source counts)")
async def list_knowledge_categories(user: dict = Depends(get_current_user)):
    """Return all knowledge categories + per-collection source counts.
    Used by /knowledge UI for the Collection-Dropdown filter.
    Bug #218c: Also surface collections stored in metadata->>'collection'
    so auto-imported knowledge (which sets metadata.collection) shows up
    in the dropdown. Falls back to knowledge_categories table for older rows.
    """
    from app.db.database import get_db_connection
    from sqlalchemy import text as _t
    with get_db_connection() as conn:
        # Aggregate collections from metadata->>'collection'
        meta_rows = conn.execute(_t("""
            SELECT metadata->>'collection' AS collection,
                   COUNT(*) AS cnt
            FROM knowledge
            WHERE metadata->>'collection' IS NOT NULL
              AND metadata->>'collection' != ''
            GROUP BY metadata->>'collection'
            ORDER BY collection
        """)).mappings().all()
    out = []
    for r in meta_rows:
        coll = r["collection"]
        if not coll or coll == "uncategorized":
            continue
        out.append({"id": f"meta:{coll}", "name": coll, "description": f"Auto-imported from {coll}",
                    "source_count": int(r["cnt"]), "kind": "metadata"})
    # ALSO keep knowledge_categories table-based categories
    with get_db_connection() as conn:
        cat_rows = conn.execute(_t("""
            SELECT kc.id, kc.name, kc.description,
                   COALESCE(c.cnt, 0) AS source_count
            FROM knowledge_categories kc
            LEFT JOIN (
                SELECT category_id, COUNT(*) AS cnt
                FROM knowledge
                WHERE category_id IS NOT NULL
                GROUP BY category_id
            ) c ON c.category_id = kc.id
            ORDER BY kc.name
        """)).mappings().all()
        unc = conn.execute(_t("SELECT COUNT(*) FROM knowledge WHERE metadata->>'collection' IS NULL AND category_id IS NULL")).scalar() or 0
    for r in cat_rows:
        out.append({"id": r["id"], "name": r["name"], "description": r.get("description") or "",
                    "source_count": int(r["source_count"]), "kind": "category"})
    if unc > 0:
        out.append({"id": -1, "name": "uncategorized", "description": "",
                    "source_count": int(unc), "kind": "uncategorized"})
    return out


@router.get("/{knowledge_id}", response_model=Knowledge, summary="Get knowledge source")
async def get_knowledge_endpoint(
    knowledge_id: int,
    user: dict = Depends(get_current_user),
):
    ks = get_knowledge(knowledge_id)
    if not ks:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    ensure_owner(user, ks.get("user_id"))
    return ks


@router.patch("/{knowledge_id}", response_model=Knowledge, summary="Update knowledge source")
async def update_knowledge_endpoint(
    knowledge_id: int,
    payload: KnowledgeUpdate,
    user: dict = Depends(get_current_user),
):
    ks = get_knowledge(knowledge_id)
    if not ks:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    ensure_owner(user, ks.get("user_id"))
    updates = payload.model_dump(exclude_unset=True)
    with get_db_connection() as conn:
        sets = []
        params = {"id": knowledge_id}
        for k, v in updates.items():
            sets.append(f"{k} = :{k}")
            params[k] = v
        if not sets:
            return ks
        sets.append("updated_at = CURRENT_TIMESTAMP")
        result = conn.execute(
            text(f"UPDATE knowledge SET {', '.join(sets)} WHERE id = :id RETURNING *"),
            params,
        )
        conn.commit()
        row = result.mappings().first()
    if not row:
        return None
    return _stringify_datetimes(dict(row))


@router.delete("/{knowledge_id}", response_model=CountResponse, summary="Delete knowledge source",
                   dependencies=[Depends(rate_limit_write)])
async def delete_knowledge_endpoint(
    knowledge_id: int,
    user: dict = Depends(get_current_user),
):
    ks = get_knowledge(knowledge_id)
    if not ks:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    ensure_owner(user, ks.get("user_id"))
    ok = delete_knowledge(knowledge_id)
    return CountResponse(count=1 if ok else 0)





@router.delete("/{knowledge_id}", response_model=CountResponse, summary="Delete knowledge source",
                   dependencies=[Depends(rate_limit_write)])
async def delete_knowledge_endpoint(
    knowledge_id: int,
    user: dict = Depends(get_current_user),
):
    ks = get_knowledge(knowledge_id)
    if not ks:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    ensure_owner(user, ks.get("user_id"))
    ok = delete_knowledge(knowledge_id)
    return CountResponse(count=1 if ok else 0)
