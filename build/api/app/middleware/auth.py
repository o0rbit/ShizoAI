"""
Auth Middleware — Verify bearer tokens
"""

from fastapi import Header, HTTPException
from typing import Optional

from app.core.auth import verify_token


async def get_bearer_token(authorization: Optional[str] = Header(None)) -> dict:
    """Dependency to verify bearer token and return claims."""
    if not authorization:
        raise HTTPException(401, "Missing authorization header")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Invalid authorization header format")
    
    token = authorization[7:]  # Remove "Bearer "
    claims = verify_token(token)
    
    if not claims:
        raise HTTPException(401, "Invalid or expired token")
    
    return claims


async def get_optional_bearer_token(authorization: Optional[str] = Header(None)) -> Optional[dict]:
    """Optional bearer token verification."""
    if not authorization:
        return None
    
    if not authorization.startswith("Bearer "):
        return None
    
    token = authorization[7:]
    return verify_token(token)


def get_claims() -> dict:
    """Get claims from request state (set by middleware)."""
    from fastapi import Request
    # This is a placeholder - actual implementation depends on middleware
    return {"subject": "anonymous", "username": "", "is_admin": False}