"""Application configuration loaded from environment variables.

Never store real secrets or passwords in source code (NFR-07).
"""

import os
import secrets
from dataclasses import dataclass, field
from typing import List


def _parse_origins(raw: str) -> List[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = "AquaShare API"
    app_version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    env: str = field(default_factory=lambda: os.getenv("AQUASHARE_ENV", "development"))
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "AQUASHARE_DATABASE_URL", "sqlite:///./aquashare.db"
        )
    )
    # In development without an explicit env var, generate a process-local random key.
    # Never commit a hardcoded production secret.
    secret_key: str = field(
        default_factory=lambda: os.getenv("AQUASHARE_SECRET_KEY")
        or secrets.token_urlsafe(32)
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(
            os.getenv("AQUASHARE_ACCESS_TOKEN_EXPIRE_MINUTES", "480")
        )
    )
    cors_origins: List[str] = field(
        default_factory=lambda: _parse_origins(
            os.getenv(
                "AQUASHARE_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
            )
        )
    )
    rate_limit_login_per_min: int = field(
        default_factory=lambda: int(os.getenv("AQUASHARE_RATE_LIMIT_LOGIN", "15"))
    )
    rate_limit_reports_per_min: int = field(
        default_factory=lambda: int(os.getenv("AQUASHARE_RATE_LIMIT_REPORTS", "10"))
    )
    seed_sample_data: bool = field(
        default_factory=lambda: os.getenv("AQUASHARE_SEED_SAMPLE_DATA", "true").lower()
        in ("1", "true", "yes")
    )
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB upload cap


settings = Settings()
