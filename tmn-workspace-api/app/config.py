from __future__ import annotations

from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    jwt_secret: str
    client_origin: str = "http://localhost:1234"

    chat_workspace_enabled: bool = True
    tasks_enabled: bool = True
    max_items_per_submission: int = 200

    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    r2_public_base_url: str = ""
    r2_endpoint_url: str = ""

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    otp_debug_code: str = ""
    test_mode: bool = False

    access_token_minutes: int = 1440
    refresh_token_days: int = 30
    rate_limit_per_hour: int = 60
    task_assignment_minutes: int = 15
    otp_ttl_minutes: int = 10
    upload_max_bytes: int = 10 * 1024 * 1024
    presign_expires_seconds: int = 600

    vetting_api_url: str = ""
    vetting_callback_secret: str = ""
    admin_email: str = ""
    admin_password: str = ""

    def r2_endpoint(self) -> Optional[str]:
        if self.r2_endpoint_url:
            return self.r2_endpoint_url
        if self.r2_account_id:
            return "https://{0}.r2.cloudflarestorage.com".format(self.r2_account_id)
        return None

    def r2_configured(self) -> bool:
        return bool(
            self.r2_bucket
            and self.r2_access_key_id
            and self.r2_secret_access_key
            and self.r2_endpoint()
        )


settings = Settings()
