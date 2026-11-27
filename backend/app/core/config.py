import atexit
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    database_url: SecretStr | None = None
    postgres_host: str | None = None
    postgres_port: int | None = None
    postgres_db: str | None = None
    postgres_user: str | None = None
    postgres_password: SecretStr | None = None
    postgres_lib_dir: Path | None = None
    app_env: Literal["development", "production"] = "development"
    frontend_origin: str = "http://localhost:5173"
    trusted_hosts: str = "localhost,127.0.0.1"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("frontend_origin")
    @classmethod
    def validate_frontend_origins(cls, value: str) -> str:
        origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        if not origins:
            raise ValueError("Configure at least one explicit frontend origin.")
        for origin in origins:
            parsed = urlsplit(origin)
            if (
                origin == "*"
                or parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or parsed.path
                or parsed.query
                or parsed.fragment
                or parsed.username is not None
                or parsed.password is not None
            ):
                raise ValueError(
                    "Frontend origins must be explicit HTTP or HTTPS origins."
                )
            try:
                parsed.port
            except ValueError as exc:
                raise ValueError("Frontend origin has an invalid port.") from exc
        return ",".join(origins)

    @field_validator("trusted_hosts")
    @classmethod
    def validate_trusted_hosts(cls, value: str) -> str:
        hosts = [host.strip() for host in value.split(",") if host.strip()]
        if not hosts or "*" in hosts:
            raise ValueError("Configure explicit trusted hosts; wildcards are not allowed.")
        for host in hosts:
            try:
                parsed = urlsplit(f"//{host}")
                valid_host = (
                    parsed.hostname is not None
                    and parsed.port is None
                    and not parsed.path
                    and not parsed.query
                    and not parsed.fragment
                    and parsed.username is None
                    and parsed.password is None
                )
            except ValueError:
                valid_host = False
            if not valid_host:
                raise ValueError("Trusted hosts must be host names or IP addresses.")
        return ",".join(hosts)

    @property
    def frontend_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origin.split(",")]

    @property
    def trusted_host_list(self) -> list[str]:
        return [host.strip() for host in self.trusted_hosts.split(",")]

    @property
    def session_cookie_name(self) -> str:
        if self.app_env == "production":
            return "__Host-learning_tracker_session"
        return "learning_tracker_session"

    @property
    def session_cookie_secure(self) -> bool:
        return self.app_env == "production"

    @property
    def sqlalchemy_url(self) -> URL:
        if self.database_url is not None:
            return make_url(self.database_url.get_secret_value())
        if (
            self.postgres_host is None
            or self.postgres_port is None
            or self.postgres_db is None
            or self.postgres_user is None
            or self.postgres_password is None
        ):
            raise ValueError(
                "Set DATABASE_URL or all POSTGRES_* values in the project-root .env"
            )
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
if os.name == "nt" and settings.postgres_lib_dir is not None:
    postgres_lib_dir = str(settings.postgres_lib_dir)
    os.environ["PATH"] = postgres_lib_dir + os.pathsep + os.environ.get("PATH", "")
    dll_directory_handle = os.add_dll_directory(postgres_lib_dir)
    atexit.register(dll_directory_handle.close)
