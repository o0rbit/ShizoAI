"""
LLM Provider REST Router (Phase 10, 2026-07-06)
================================================
CRUD for LLM provider configurations + connection test.

Phase 10 note: API keys are stored encrypted via env_store. The
LLMProvider row only holds a `api_key_ref` (pointer to env var).
On create, we encrypt + store the key + write the ref.
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import (
    LLMProvider, LLMProviderCreate, LLMProviderUpdate,
    LLMProviderTest, CountResponse,
)
from app.db.database import get_db_connection

logger = logging.getLogger("shizoai.api.llm_providers")
router = APIRouter(prefix="/llm_providers", tags=["llm_providers"])


def _normalize_row(row) -> dict:
    d = dict(row)
    import json
    for jf in ("available_models", "parameters"):
        v = d.get(jf)
        if isinstance(v, str):
            try:
                d[jf] = json.loads(v)
            except Exception:
                d[jf] = [] if jf == "available_models" else {}
    for tf in ("created_at", "updated_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    # Never return api_key_ref plaintext
    return d


@router.get("", response_model=list[LLMProvider], summary="List LLM providers")
async def list_llm_providers_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    provider_type: Optional[str] = None,
):
    sql = "SELECT * FROM llm_providers WHERE 1=1"
    params = {"limit": pagination.limit, "offset": pagination.offset}
    if user_filter(user) is not None:
        # Bug #218-OIDC-SHARED-POOL: OIDC users (non-admin) see the system
        # pool inserted under user_id='0' OR their own rows.
        # Bug #218-GLOBAL-CONTENT (2026-07-23): LLM providers are global.
        sql += " AND (user_id IS NULL OR user_id = '0')"
        params.pop("user_id", None)
    if provider_type is not None:
        sql += " AND provider_type = :provider_type"
        params["provider_type"] = provider_type
    sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [_normalize_row(r) for r in rows]


@router.post("", response_model=LLMProvider, status_code=status.HTTP_201_CREATED, summary="Create LLM provider", dependencies=[Depends(rate_limit_write)])
async def create_llm_provider_endpoint(
    payload: LLMProviderCreate,
    user: dict = Depends(get_current_user),
):
    """Create LLM provider. `api_key` is encrypted and stored in env_store;
    only the reference (name) is persisted in the row."""
    import json
    # Bug #62: removed unused import 'set_env_var' (doesn't exist in env_store).

    api_key_ref = None
    if payload.api_key:
        # Store encrypted in env_store under a per-provider key
        from app.env import env_store
        api_key_ref = f"llm_{payload.provider_type}_{payload.name}_key"
        if not env_store.get_env_var(api_key_ref):
            env_store.create_env_var(
                name=api_key_ref,
                value=payload.api_key,
                description=f"API key for {payload.name}",
                category="llm_api_key",
                allowed_actions=["read"],
            )
        else:
            env_store.update_env_var(api_key_ref, value=payload.api_key)
    sql = text("""
        INSERT INTO llm_providers
            (name, provider_type, api_base, api_key_ref, model,
             available_models, parameters, is_active, is_default, user_id)
        VALUES
            (:name, :provider_type, :api_base, :api_key_ref, :model,
             :available_models, :parameters, :is_active, :is_default, :user_id)
        RETURNING *
    """)
    params = {
        "name": payload.name, "provider_type": payload.provider_type,
        "api_base": payload.api_base, "api_key_ref": api_key_ref,
        "model": payload.model,
        "available_models": json.dumps(payload.available_models),
        "parameters": json.dumps(payload.parameters),
        "is_active": payload.is_active, "is_default": payload.is_default,
        "user_id": user["id"],
    }
    with get_db_connection() as conn:
        row = conn.execute(sql, params).mappings().first()
        conn.commit()
    return _normalize_row(row)


@router.get("/catalog", summary="Aggregate catalog of all provider+model combinations (Bug #218e)")
async def get_llm_catalog_endpoint(
    user: dict = Depends(get_current_user),
):
    """Return a flattened model catalog across all enabled providers.
    UI uses this to show the dropdown counts in the streamlit-parity header
    (e.g. "4 providers · 31 models").

    Bug #221-OLLAMA-ZERO-MODELS (2026-07-29): The catalog was keyed by the
    DB row name (e.g. "Ollama (local)") but the webui looks up models by
    the *PROVIDER_SPECS* schema name (e.g. "Ollama"). Result: every Ollama
    lookup returned 0 models. This endpoint now publishes the catalog under
    BOTH the schema name and the DB row name, so the UI lookup
    `catalog.catalog?.[s.name]` resolves and the "X models" badge in the
    schema table, plus the Model Catalog filter, both work.
    """
    import json as _json
    try:
        from sqlalchemy import text as _t
        with get_db_connection() as conn:
            rows = conn.execute(_t("""
                SELECT id, name, provider_type, available_models
                FROM llm_providers
                WHERE is_active = true
                ORDER BY name
            """)).mappings().all()
    except Exception:
        rows = []
    # Build a name-mapping from DB row name → PROVIDER_SPECS schema name.
    # Examples: "Ollama (local)" → "Ollama", "vLLM (local)" → "vLLM",
    # "Unsloth (local)" → "Unsloth", "Ollama Cloud" → "Ollama Cloud".
    schema_name_map: dict[str, str] = {}
    try:
        from app.llm.llm_providers import PROVIDER_SPECS
        for spec in PROVIDER_SPECS:
            schema_name_map[spec.name] = spec.name
    except Exception:
        pass
    # Helper: derive a canonical schema name from a DB row name by stripping
    # " (local)" / " (Cloud)" suffix and matching against PROVIDER_SPECS.
    def _schema_name_for(db_name: str) -> str:
        if db_name in schema_name_map:
            return db_name
        stripped = db_name.replace(" (local)", "").replace(" (Cloud)", "").strip()
        # Prefer exact match against schema (case-insensitive)
        for spec_name in schema_name_map:
            if spec_name.lower() == stripped.lower():
                return spec_name
        return db_name
    catalog: dict = {}
    total_models = 0
    providers_with_models = 0
    for r in rows:
        am = r.get("available_models")
        if isinstance(am, str):
            try:
                am = _json.loads(am)
            except Exception:
                am = []
        if not isinstance(am, list):
            am = []
        names = [str(x) for x in am if x]
        if not names:
            continue
        # Publish under BOTH names so the webui (which uses schema name)
        # and any other consumer (which uses DB row name) both work.
        primary_key = _schema_name_for(r["name"])
        catalog[primary_key] = names
        if r["name"] != primary_key:
            catalog[r["name"]] = names
        total_models += len(names)
        providers_with_models += 1
    return {"catalog": catalog, "total_models": total_models,
            "providers_with_models": providers_with_models}


# ═══════════════════════════════════════════════════════════════════════
# Bug #224 (2026-07-25): 4 endpoints missing from frontend-backend contract
# Frontend calls these but they were never implemented:
#   - POST /api/llm_providers/sync
#   - GET /api/llm_providers/usage
#   - GET /api/llm_providers/provider-schema
# (the fourth, /api/oauth/config, goes to oauth.py)
# ═══════════════════════════════════════════════════════════════════════

@router.post("/sync", response_model=dict, summary="Sync LLM provider config from env vars to DB")
async def sync_llm_providers_endpoint(
    user: dict = Depends(get_current_user),
):
    """Re-seed LLM providers from environment. Used by the SYNC button in the LLM page.

    Bug #221-REFRESH-ENDPOINT (2026-07-29): was a no-op ("just count rows").
    Now actually re-runs the live-fetch for every provider that has an API key
    or a host set, updating `available_models` in the DB. This is the path
    the UI "Refresh" button needs to hit.
    """
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    try:
        # Bug #221: actually re-run the seeder so available_models is refreshed
        from seed_llm_providers import seed_llm_providers_from_env
        new_count = seed_llm_providers_from_env()
        from app.db.database import get_db_connection
        from sqlalchemy import text
        with get_db_connection() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM llm_providers")).scalar()
        return {"ok": True, "count": count, "seeded": new_count}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.post("/refresh", response_model=dict, summary="Re-fetch available models for all providers")
async def refresh_llm_providers_endpoint(
    user: dict = Depends(get_current_user),
):
    """Bug #221-REFRESH-ENDPOINT (2026-07-29): the webui calls this endpoint
    on the "Refresh models" button, but until today it returned 404. This
    endpoint is the same as /sync but explicitly named for the UI's refresh
    action so the URI contract is preserved.
    """
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    return await sync_llm_providers_endpoint(user=user)


@router.get("/usage", response_model=dict, summary="Aggregate LLM usage from llm_usage_events")
async def get_llm_usage_endpoint(
    user: dict = Depends(get_current_user),
):
    """Get aggregated usage (events + totals) per provider/model. Compatible with frontend shape."""
    from app.db.database import get_db_connection
    from sqlalchemy import text
    try:
        with get_db_connection() as conn:
            rows = conn.execute(text("""
                SELECT
                    provider, model,
                    COUNT(*) as events,
                    COUNT(*) as requests,
                    SUM(prompt_tokens) as prompt_tokens,
                    SUM(completion_tokens) as completion_tokens,
                    SUM(total_tokens) as total_tokens
                FROM llm_usage_events
                WHERE user_id = :uid OR :is_admin = true
                GROUP BY provider, model
                ORDER BY events DESC
                LIMIT 100
            """), {"uid": user.get("id"), "is_admin": user.get("is_admin", False)}).mappings().all()
        usage = [dict(r) for r in rows]
        totals = {
            "requests": sum(int(r.get("requests") or 0) for r in usage),
            "prompt_tokens": sum(int(r.get("prompt_tokens") or 0) for r in usage),
            "completion_tokens": sum(int(r.get("completion_tokens") or 0) for r in usage),
            "total_tokens": sum(int(r.get("total_tokens") or 0) for r in usage),
        }
        return {"usage": usage, "totals": totals}
    except Exception as e:
        return {"usage": [], "totals": {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, "error": str(e)}


@router.get("/provider-schema", response_model=dict, summary="List provider schema for LLM UI")
async def get_provider_schema_endpoint(
    user: dict = Depends(get_current_user),
):
    """Return provider discovery metadata for the LLM UI (kind, default_models, env vars, etc.)."""
    try:
        import os
        from app.llm.llm_providers import PROVIDER_SPECS
        from app.oauth.oauth_config import is_oauth_capable
        from app.oauth import oauth_store
        providers = []
        for spec in PROVIDER_SPECS:
            # Check if any token env var is set
            api_key_set = any(bool(os.environ.get(e)) for e in (spec.token_env or []))
            # Check if any host env var is set
            host_set = any(bool(os.environ.get(e)) for e in (spec.host_env or []))
            oauth_id = getattr(spec, 'oauth_id', None)
            oauth_capable = bool(oauth_id) and is_oauth_capable(oauth_id) if oauth_id else False
            oauth_configured = False
            oauth_valid = False
            if oauth_id:
                oauth_configured = oauth_store.is_token_valid(oauth_id, margin_seconds=300)
                oauth_valid = oauth_store.is_token_valid(oauth_id, margin_seconds=300)
            providers.append({
                "name": spec.name,
                "kind": spec.kind,
                "default_host": spec.default_host,
                "default_models": list(spec.default_models),
                "token_env": list(spec.token_env),
                "host_env": list(spec.host_env),
                "api_key_required": bool(spec.token_env),
                "oauth_capable": oauth_capable,
                "oauth_id": oauth_id,
                "api_key_set": api_key_set,
                "host_set": host_set,
                "oauth_configured": oauth_configured,
                "oauth_valid": oauth_valid,
                "configured": api_key_set or host_set or oauth_configured,
                "description": "",
                "auth_header": spec.auth_header,
            })
        return {"providers": providers}
    except Exception as e:
        return {"providers": [], "error": str(e)}

@router.get("/{provider_id}", response_model=LLMProvider, summary="Get LLM provider")
async def get_llm_provider_endpoint(
    provider_id: int,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM llm_providers WHERE id = :id"),
                           {"id": provider_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="LLM provider not found")
    ensure_owner(user, row.get("user_id"))
    return _normalize_row(row)


@router.patch("/{provider_id}", response_model=LLMProvider, dependencies=[Depends(rate_limit_write)])
async def update_llm_provider_endpoint(
    provider_id: int,
    payload: LLMProviderUpdate,
    user: dict = Depends(get_current_user),
):
    import json
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM llm_providers WHERE id = :id"),
                           {"id": provider_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="LLM provider not found")
    ensure_owner(user, row.get("user_id"))

    updates = payload.model_dump(exclude_unset=True)
    # If api_key updated, re-encrypt and store
    if "api_key" in updates:
        from app.env import env_store
        new_key = updates.pop("api_key")
        if new_key is not None:
            api_key_ref = f"llm_{row['provider_type']}_{updates.get('name', row['name'])}_key"
            if env_store.get_env_var(api_key_ref):
                env_store.update_env_var(api_key_ref, value=new_key)
            else:
                env_store.create_env_var(
                    name=api_key_ref,
                    value=new_key,
                    description=f"API key for {updates.get('name', row['name'])}",
                    category="llm_api_key",
                    allowed_actions=["read"],
                )
            updates["api_key_ref"] = api_key_ref

    if not updates:
        return _normalize_row(row)

    sets = []
    params = {"id": provider_id}
    for k, v in updates.items():
        if k in ("available_models",):
            v = json.dumps(v)
        elif k == "parameters":
            v = json.dumps(v)
        sets.append(f"{k} = :{k}")
        params[k] = v
    sets.append("updated_at = CURRENT_TIMESTAMP")
    with get_db_connection() as conn:
        result = conn.execute(
            text(f"UPDATE llm_providers SET {', '.join(sets)} WHERE id = :id RETURNING *"),
            params,
        )
        conn.commit()
        new_row = result.mappings().first()
    return _normalize_row(new_row)


@router.delete("/{provider_id}", response_model=CountResponse, dependencies=[Depends(rate_limit_write)])
async def delete_llm_provider_endpoint(
    provider_id: int,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM llm_providers WHERE id = :id"),
                           {"id": provider_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="LLM provider not found")
    ensure_owner(user, row.get("user_id"))
    with get_db_connection() as conn:
        conn.execute(text("DELETE FROM llm_providers WHERE id = :id"), {"id": provider_id})
        conn.commit()
    return CountResponse(count=1)


@router.post("/{provider_id}/test", response_model=LLMProviderTest, dependencies=[Depends(rate_limit_write)])
async def test_llm_provider_endpoint(
    provider_id: int,
    user: dict = Depends(get_current_user),
):
    """Make a real test call to the LLM provider. NEW in Phase 10.

    Uses the appropriate provider adapter (OpenAI / Anthropic / Ollama / Codex).
    """
    from app.oauth import oauth_store
    from app.llm import llm_providers as llm_mod
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM llm_providers WHERE id = :id"),
                           {"id": provider_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="LLM provider not found")
    ensure_owner(user, row.get("user_id"))
    provider = dict(row)
    provider_type = provider.get("provider_type")
    try:
        if provider_type == "openai" or provider_type == "openrouter" or provider_type == "groq":
            return await llm_mod.test_openai_compatible(provider, oauth_store)
        elif provider_type == "anthropic":
            return await llm_mod.test_anthropic(provider, oauth_store)
        elif provider_type == "ollama":
            return await llm_mod.test_ollama(provider)
        elif provider_type == "azure":
            return await llm_mod.test_azure(provider)
        else:
            return LLMProviderTest(ok=False, error=f"Unknown provider_type: {provider_type}")
    except Exception as e:
        return LLMProviderTest(ok=False, error=str(e))
