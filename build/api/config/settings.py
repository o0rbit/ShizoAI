"""
Settings — Centralized Configuration Management
=================================================
Phase 5: Typed configuration mit Validation.

Verwendet Pydantic BaseSettings für:
- Environment Variable Parsing
- Type Safety
- Validation
- Documentation
"""
import os
import logging
from typing import Optional, List
from pydantic import BaseModel, Field, validator

logger = logging.getLogger("shizoai_gateway")

class DatabaseSettings(BaseModel):
    """Database configuration."""
    url: str = Field(default="postgresql://shizoai:shizoai@o0rb-global-db:5432/shizoai")
    pool_size: int = Field(default=10, ge=1, le=100)
    max_overflow: int = Field(default=20, ge=0, le=50)
    pool_timeout: int = Field(default=30, ge=1, le=300)
    pool_recycle: int = Field(default=3600, ge=300)
    
    @validator("url")
    def validate_url(cls, v):
        if not v.startswith("postgresql"):
            raise ValueError("URL must be a PostgreSQL connection string")
        return v

class SecuritySettings(BaseModel):
    """Security configuration."""
    api_keys: List[str] = Field(default_factory=list)
    api_key_header: str = Field(default="X-Api-Key")
    enabled: bool = Field(default=True)

class RateLimitSettings(BaseModel):
    """Rate limiting configuration."""
    enabled: bool = Field(default=True)
    default_requests: int = Field(default=100, ge=1)
    default_window_seconds: int = Field(default=60, ge=1)
    chat_requests: int = Field(default=20, ge=1)
    order_requests: int = Field(default=10, ge=1)

class MCPSettings(BaseModel):
    """MCP Server configuration."""
    enabled: bool = Field(default=True)
    mount_path: str = Field(default="/mcp-server")
    sse_path: str = Field(default="/mcp/sse")

class ServerSettings(BaseModel):
    """Server configuration."""
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8080, ge=1, le=65535)
    workers: int = Field(default=1, ge=1, le=16)
    reload: bool = Field(default=False)
    log_level: str = Field(default="info")

class Settings(BaseModel):
    """
    Main settings class.
    
    Alle Konfiguration kommt aus Environment Variables:
    - SHIZOAI_* Prefix
    - DB_* Prefix (für Database)
    - RATE_LIMIT_* Prefix
    - SERVER_* Prefix
    
    Example .env:
        SHIZOAI_API_KEY=my-secret-key
        SHIZOAI_DB_URL=postgresql://user:pass@host:5432/db
        SHIZOAI_RATE_LIMIT_ENABLED=true
    """
    # ── Database ──
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    
    # ── Security ──
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    
    # ── Rate Limiting ──
    rate_limit: RateLimitSettings = Field(default_factory=RateLimitSettings)
    
    # ── MCP Server ──
    mcp: MCPSettings = Field(default_factory=MCPSettings)
    
    # ── Server ──
    server: ServerSettings = Field(default_factory=ServerSettings)
    
    @classmethod
    def from_env(cls) -> "Settings":
        """
        Load settings from environment variables.
        
        Environment variables werden automatisch geparsed:
        - SHIZOAI_API_KEYS=k1,k2,k3 → security.api_keys = ["k1", "k2", "k3"]
        - SHIZOAI_DB_URL=... → database.url = ...
        """
        # Parse API keys
        api_keys_str = os.getenv("SHIZOAI_API_KEYS", "")
        api_keys = [k.strip() for k in api_keys_str.split(",") if k.strip()]
        
        # Fallback to single key
        if not api_keys:
            single_key = os.getenv("SHIZOAI_API_KEY", "")
            if single_key:
                api_keys = [single_key]
        
        # Build settings
        return cls(
            database=DatabaseSettings(
                url=os.getenv("DB_URL", "postgresql://shizoai:shizoai@o0rb-global-db:5432/shizoai"),
                pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
                max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
            ),
            security=SecuritySettings(
                api_keys=api_keys,
                api_key_header=os.getenv("API_KEY_HEADER", "X-Api-Key"),
                enabled=os.getenv("SECURITY_ENABLED", "true").lower() == "true",
            ),
            rate_limit=RateLimitSettings(
                enabled=os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true",
                default_requests=int(os.getenv("RATE_LIMIT_DEFAULT", "100")),
                default_window_seconds=int(os.getenv("RATE_LIMIT_WINDOW", "60")),
            ),
            mcp=MCPSettings(
                enabled=os.getenv("MCP_ENABLED", "true").lower() == "true",
            ),
            server=ServerSettings(
                host=os.getenv("SERVER_HOST", "0.0.0.0"),
                port=int(os.getenv("SERVER_PORT", "8080")),
                reload=os.getenv("SERVER_RELOAD", "false").lower() == "true",
                log_level=os.getenv("LOG_LEVEL", "info"),
            )
        )
    
    def log_config(self):
        """Log configuration (sans secrets)."""
        logger.info("📋 Configuration geladen:")
        logger.info(f"   Server: {self.server.host}:{self.server.port}")
        logger.info(f"   Database: {self.database.url.split('@')[1] if '@' in self.database.url else 'configured'}")
        logger.info(f"   Security: {'enabled' if self.security.enabled else 'disabled'} ({len(self.security.api_keys)} keys)")
        logger.info(f"   Rate Limit: {'enabled' if self.rate_limit.enabled else 'disabled'}")
        logger.info(f"   MCP Server: {'enabled' if self.mcp.enabled else 'disabled'}")

# ── Global Settings Instance ──
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """Get or create the global settings."""
    global _settings
    if _settings is None:
        _settings = Settings.from_env()
        _settings.log_config()
    return _settings
