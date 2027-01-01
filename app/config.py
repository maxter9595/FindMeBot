"""Application configuration loaded from environment variables."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv


def _parse_port(value: str | None) -> int:
    try:
        return int(value) if value else 5432
    except ValueError:
        return 5432


@dataclass(frozen=True)
class Settings:
    vk_group_token: str
    vk_user_token: str
    api_long_poll_version: str
    db_name: str
    db_user: str
    db_password: str
    db_host: str
    db_port: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            vk_group_token=os.getenv("VK_GROUP_TOKEN", ""),
            vk_user_token=os.getenv("VK_USER_TOKEN", ""),
            api_long_poll_version=os.getenv("API_LONG_POLL_VERSION", "5.131"),
            db_name=os.getenv("DB_NAME", "findme_db"),
            db_user=os.getenv("USER_NAME_DB", "postgres"),
            db_password=os.getenv("USER_PASSWORD_DB", "postgres"),
            db_host=os.getenv("DB_HOST", "localhost"),
            db_port=_parse_port(os.getenv("DB_PORT")),
        )


def build_database_url() -> str:
    """Build the SQLAlchemy database URL from environment variables."""
    settings = Settings.from_env()
    return (
        f"postgresql://{settings.db_user}:{settings.db_password}"
        f"@{settings.db_host}:{settings.db_port}/{settings.db_name}"
    )
