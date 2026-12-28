from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Multi-Cloud DR & Business Continuity Framework"
    APP_ENV: str = "development"
    DATABASE_URL: str = "sqlite:///./multicloud_dr.db"

    TARGET_RTO_SECONDS: int = 900   # 15 minutes
    TARGET_RPO_SECONDS: int = 300   # 5 minutes

    AWS_ENABLED: bool = False
    AWS_REGION: str = "ap-south-1"
    AWS_S3_BACKUP_BUCKET: str = ""
    AWS_ECS_CLUSTER: str = ""
    AWS_RDS_INSTANCE_ID: str = ""

    AZURE_ENABLED: bool = False
    AZURE_REGION: str = "centralindia"
    AZURE_RESOURCE_GROUP: str = ""
    AZURE_CONTAINER_APP: str = ""
    AZURE_POSTGRES_SERVER: str = ""
    AZURE_STORAGE_ACCOUNT: str = ""

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:8000,http://127.0.0.1:8000"
    SNAPSHOT_DIR: str = str(Path(__file__).resolve().parents[1] / "snapshots")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
Path(settings.SNAPSHOT_DIR).mkdir(parents=True, exist_ok=True)
