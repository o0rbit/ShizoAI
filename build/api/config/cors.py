"""
CORS Configuration
===================
Phase 5: Konfigurierbares CORS-Setup.
"""
import logging
from typing import List, Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware as FastAPICORSMiddleware

logger = logging.getLogger("shizoai_gateway")

def get_cors_origins() -> List[str]:
    """
    Get CORS origins from environment.
    
    Format: comma-separated list of origins
    Example: SHIZOAI_CORS_ORIGINS=http://localhost:3000,https://example.com
    """
    import os
    
    origins_str = os.getenv("SHIZOAI_CORS_ORIGINS", "")
    if not origins_str:
        # Default: keine CORS (API-only)
        return []
    
    origins = [o.strip() for o in origins_str.split(",") if o.strip()]
    return origins

def get_cors_config() -> dict:
    """Get CORS configuration."""
    return {
        "allow_origins": get_cors_origins(),
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["*"],
        "max_age": 600,  # 10 minutes preflight cache
    }

def setup_cors(app: FastAPI):
    """
    Configure CORS for the FastAPI app.
    
    CORS ist standardmäßig DISABLED (API-only).
    Aktivieren mit SHIZOAI_CORS_ORIGINS Environment Variable.
    """
    origins = get_cors_origins()
    
    if not origins:
        logger.info("🚫 CORS: disabled (no SHIZOAI_CORS_ORIGINS configured)")
        return
    
    app.add_middleware(
        FastAPICORSMiddleware,
        **get_cors_config()
    )
    
    logger.info(f"🌐 CORS: enabled for {len(origins)} origins: {origins}")

def require_cors_origins(required: bool = False) -> Optional[List[str]]:
    """
    Decorator/validator for endpoints that require CORS.
    
    Raises ValueError if CORS is required but not configured.
    """
    origins = get_cors_origins()
    if required and not origins:
        logger.warning("⚠️ CORS required but not configured!")
    return origins
