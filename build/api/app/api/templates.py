"""
Template REST Router (Phase 11, 2026-07-06)
============================================
Crew templates (reusable crew blueprints).

Backed by `crew_templates` + `template_categories` tables.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy import text
from pydantic import BaseModel

from app.api.deps import ensure_owner, get_current_user
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import (
    CrewTemplate, CrewTemplateCreate, CrewTemplateUpdate, CountResponse,
)
from app.db.database import get_db_connection
from markdown_template_parser import parse_crew_markdown

logger = logging.getLogger("shizoai.api.templates")
router = APIRouter(prefix="/templates", tags=["templates"])


def _row_to_template(row) -> dict:
    d = dict(row)
    cd = d.get("crew_data")
    if isinstance(cd, str):
        try:
            d["crew_data"] = json.loads(cd)
        except Exception:
            d["crew_data"] = {}
    for tf in ("created_at", "updated_at", "last_used_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    d["id"] = str(d["id"])
    if d.get("category_id") is not None and isinstance(d["category_id"], int):
        d["category_id"] = str(d["category_id"])
    if d.get("source_crew_id") is not None and isinstance(d["source_crew_id"], int):
        d["source_crew_id"] = str(d["source_crew_id"])
    d["is_builtin"] = bool(d.get("is_builtin", False))
    d["is_active"] = bool(d.get("is_active", True))
    # Bug #218-preview: serialise crew_data as yaml so the UI preview modal shows content
    cd = d.get("crew_data")
    if isinstance(cd, dict) and cd:
        try:
            import yaml as _yaml
            d["yaml"] = _yaml.safe_dump(cd, allow_unicode=True, sort_keys=False)
            d["crew_yaml"] = d["yaml"]
        except Exception:
            # Fallback: JSON
            d["yaml"] = json.dumps(cd, ensure_ascii=False, indent=2)
            d["crew_yaml"] = d["yaml"]
    return d


@router.get("", response_model=list[CrewTemplate], summary="List crew templates")
async def list_templates(
    user: dict = Depends(get_current_user),
    category_id: str = None,
    builtin_only: bool = False,
):
    sql = "SELECT * FROM crew_templates WHERE is_active = true"
    params = {}
    if category_id:
        sql += " AND category_id = :cid"
        params["cid"] = category_id
    if builtin_only:
        sql += " AND is_builtin = true"
    sql += " ORDER BY name ASC"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [_row_to_template(r) for r in rows]


@router.post("", response_model=CrewTemplate, status_code=status.HTTP_201_CREATED, summary="Create template",
             dependencies=[Depends(rate_limit_write)])
async def create_template(
    payload: CrewTemplateCreate,
    user: dict = Depends(get_current_user),
):
    sql = text("""
        INSERT INTO crew_templates
            (name, description, crew_data, source_crew_id, category_id, is_builtin, is_active, user_id)
        VALUES
            (:name, :desc, :crew_data, :source_crew_id, :cat_id, false, true, :uid)
        RETURNING *
    """)
    params = {
        "name": payload.name,
        "desc": payload.description,
        "crew_data": json.dumps(payload.crew_data),
        "source_crew_id": payload.source_crew_id,
        "cat_id": payload.category_id,
        "uid": user["id"],
    }
    with get_db_connection() as conn:
        row = conn.execute(sql, params).mappings().first()
        conn.commit()
    return _row_to_template(row)


@router.get("/{template_id}", response_model=CrewTemplate, summary="Get template")
async def get_template(
    template_id: str,
    user: dict = Depends(get_current_user),
):
    # FastAPI route-order workaround: literal routes like /export_markdown and
    # /import_markdown are POST-only, but if someone hits them with GET the
    # router would dispatch here with template_id="export_markdown". Validate.
    try:
        tid_int = int(template_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Template not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"),
                           {"id": tid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Template not found")
    return _row_to_template(row)


@router.patch("/{template_id}", response_model=CrewTemplate, summary="Update template",
                 dependencies=[Depends(rate_limit_write)])
async def update_template(
    template_id: str,
    payload: CrewTemplateUpdate,
    user: dict = Depends(get_current_user),
):
    # Bug #31 workaround: validate int.
    try:
        tid_int = int(template_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Template not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"),
                           {"id": tid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Template not found")
    if row.get("is_builtin"):
        raise HTTPException(status_code=403, detail="Builtin templates are read-only")
    # Bug #48: require admin to update non-builtin templates (unless owner).
    ensure_owner(user, row.get("user_id"))
    updates = payload.model_dump(exclude_unset=True)
    if "crew_data" in updates:
        updates["crew_data"] = json.dumps(updates["crew_data"])
    if not updates:
        return _row_to_template(row)
    sets = []
    params = {"id": template_id}
    for k, v in updates.items():
        col = k
        sets.append(f"{col} = :{col}")
        params[col] = v
    sets.append("updated_at = CURRENT_TIMESTAMP")
    with get_db_connection() as conn:
        result = conn.execute(
            text(f"UPDATE crew_templates SET {', '.join(sets)} WHERE id = :id RETURNING *"),
            params,
        )
        conn.commit()
        new_row = result.mappings().first()
    return _row_to_template(new_row)


@router.delete("/{template_id}", response_model=CountResponse, summary="Delete template",
                   dependencies=[Depends(rate_limit_write)])
async def delete_template(
    template_id: str,
    user: dict = Depends(get_current_user),
):
    # Bug #32 workaround: validate int.
    try:
        tid_int = int(template_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Template not found")
    # Bug #40: require admin to delete templates.
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"),
                           {"id": tid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Template not found")
    if row.get("is_builtin"):
        raise HTTPException(status_code=403, detail="Builtin templates cannot be deleted")
    with get_db_connection() as conn:
        conn.execute(text("DELETE FROM crew_templates WHERE id = :id"), {"id": template_id})
        conn.commit()
    return CountResponse(count=1)


# ── Import/Export helpers ──

@router.get("/{template_id}/export", summary="Export template as JSON")
async def export_template(
    template_id: str,
    user: dict = Depends(get_current_user),
):
    """Export a template as a portable JSON string."""
    # Bug #35 workaround: validate int.
    try:
        tid_int = int(template_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Template not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"),
                           {"id": tid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Template not found")
    t = _row_to_template(row)
    t.pop("user_id", None)
    return {"json": json.dumps(t, indent=2, default=str)}

class MarkdownExportRequest(BaseModel):
    template_id: int


@router.post("/import_markdown", summary="Import canonical crew Markdown")
async def import_template_markdown(
    files: List[UploadFile] = File(...),
    category: Optional[str] = Form(None),
    user: dict = Depends(get_current_user),
):
    imported, skipped = [], []
    with get_db_connection() as conn:
        for upload in files:
            try:
                raw = await upload.read()
                parsed = parse_crew_markdown(raw.decode("utf-8"), upload.filename or "Crew", f"ui:{upload.filename}", category)
                if not parsed:
                    skipped.append({"file": upload.filename, "reason": "No agents found"}); continue
                data = json.dumps({"agents": parsed["agents"], "tasks": parsed["tasks"], "goal": parsed["goal"]})
                existing = conn.execute(text("SELECT id FROM crew_templates WHERE name=:name AND user_id=:uid"), {"name": parsed["name"], "uid": user["id"]}).scalar()
                params = {"name": parsed["name"], "desc": parsed["description"], "cat": parsed["category"], "data": data, "uid": user["id"]}
                if existing:
                    conn.execute(text("UPDATE crew_templates SET description=:desc, category=:cat, template_data=:data, updated_at=CURRENT_TIMESTAMP WHERE id=:id"), {**params, "id": existing})
                else:
                    conn.execute(text("INSERT INTO crew_templates (name,description,category,template_data,user_id,is_builtin,created_at,updated_at) VALUES (:name,:desc,:cat,:data,:uid,FALSE,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"), params)
                imported.append({"file": upload.filename, "name": parsed["name"], "category": parsed["category"], "agents": len(parsed["agents"]), "tasks": len(parsed["tasks"])})
            except Exception as exc:
                skipped.append({"file": upload.filename, "reason": str(exc)})
        conn.commit()
    return {"success": True, "imported": imported, "skipped": skipped, "totals": {"imported_count": len(imported), "skipped_count": len(skipped)}}


def _template_markdown(row: dict) -> str:
    data = row.get("template_data") or {}
    if isinstance(data, str): data = json.loads(data)
    lines = [f"# {row['name']}", "", f"**Crew Goal:** {data.get('goal') or row.get('description') or ''}", "", "## Agents", ""]
    for agent in data.get("agents", []):
        lines += [f"### {agent.get('name') or agent.get('role') or 'Agent'}", f"- **Role:** {agent.get('role', '')}", f"- **Goal:** {agent.get('goal', '')}", f"- **Backstory:** {agent.get('backstory', '')}", f"- **Tools:** {', '.join(agent.get('tools') or [])}", ""]
    lines += ["## Tasks", ""]
    for task in data.get("tasks", []): lines += [f"### {task.get('name', 'task')}", task.get('description', ''), ""]
    return "\n".join(lines).rstrip() + "\n"


@router.post("/export_markdown", summary="Export canonical crew Markdown")
async def export_template_markdown(payload: MarkdownExportRequest, user: dict = Depends(get_current_user)):
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id=:id AND (user_id=:uid OR user_id IS NULL)"), {"id": payload.template_id, "uid": user["id"]}).mappings().first()
    if not row: raise HTTPException(status_code=404, detail="Template not found")
    markdown = _template_markdown(dict(row))
    return {"success": True, "template_id": row["id"], "name": row["name"], "category": row.get("category") or "uncategorized", "markdown": markdown}



# ── Auto-Reimport (Streamlit parity) ─────────────────────────────────────
@router.post("/auto_reimport", summary="Re-run auto-import from assets/crews/**/*.md")
async def auto_reimport_templates(user: dict = Depends(get_current_user)):
    """Scans assets/crews/**/*.md and UPSERTs into crew_templates (idempotent)."""
    from app.db.database import get_db_connection
    from sqlalchemy import text as _t
    import json
    CANDIDATE_DIRS = [
        "/tmp/assets-crews",
        "/ShizoAI-Studio/crews",
        "/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews",
    ]
    base = next((Path(p) for p in CANDIDATE_DIRS if Path(p).is_dir()), None)
    if not base:
        return {"imported_count": 0, "skipped_count": 0, "total": 0, "error": "no crew assets directory"}
    files = sorted(base.rglob("*.md"))
    imported = skipped = 0
    with get_db_connection() as conn:
        for md in files:
            try:
                txt = md.read_text(encoding="utf-8", errors="ignore")
                h1 = re.search(r'^#\s+(.+)', txt, re.MULTILINE)
                name = (h1.group(1).strip() if h1 else md.stem).lstrip("\U0001F300-\U0001FAFF\u2600-\u27BF").strip()[:200]
                goal_m = re.search(r'\*\*Crew Goal:\*\*\s*(.+)', txt)
                goal = goal_m.group(1).strip()[:500] if goal_m else ""
                rel_cat = md.parent.relative_to(base).parts[0] if md.parent != base else "general"
                cat_row = conn.execute(_t("SELECT id FROM template_categories WHERE name=:n"), {"n": rel_cat}).fetchone()
                if not cat_row:
                    cat_row = conn.execute(_t("INSERT INTO template_categories(name,category_type) VALUES(:n,'template') RETURNING id"), {"n": rel_cat}).fetchone()
                cat_id = cat_row[0]
                crew_data = {"goal": goal, "agents": [], "tasks": [], "source": str(md)}
                conn.execute(_t("""
                    INSERT INTO crew_templates(name,description,crew_data,category_id,user_id,is_builtin,is_active)
                    VALUES (:n,:d,:c::jsonb,:uid,'0',true,true)
                    ON CONFLICT(name,user_id) DO UPDATE
                    SET description=EXCLUDED.description, crew_data=EXCLUDED.crew_data, category_id=EXCLUDED.category_id, updated_at=CURRENT_TIMESTAMP
                """), {"n": name, "d": goal[:300], "c": json.dumps(crew_data), "uid": cat_id})
                imported += 1
            except Exception:
                skipped += 1
        conn.commit()
    return {"imported_count": imported, "skipped_count": skipped, "total": len(files)}
