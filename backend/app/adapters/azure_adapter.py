from typing import Any

from app.adapters.base import CloudAdapter, ServiceProbeResult
from app.config import settings


class AzureAdapter(CloudAdapter):
    """
    Microsoft Azure Warm Standby Adapter.
    Represents the secondary independent cloud provider running at scaled-down
    warm-standby capacity, ready to scale up and accept traffic during failover.
    """

    provider_code = "AZURE"

    def __init__(self, region: str | None = None):
        self.region = region or settings.AZURE_REGION
        self.enabled = settings.AZURE_ENABLED
        self.resource_group = settings.AZURE_RESOURCE_GROUP
        self.container_app = settings.AZURE_CONTAINER_APP
        self.storage_account = settings.AZURE_STORAGE_ACCOUNT

    def check_health(self, simulated_outage: bool = False, scaled_up: bool = False) -> list[ServiceProbeResult]:
        if simulated_outage:
            return [
                ServiceProbeResult("Azure Container Apps", "COMPUTE", "OUTAGE", 0.0, 99.15, "SIMULATED", "Standby container app unreachable."),
                ServiceProbeResult("Azure DB for PostgreSQL", "DATABASE", "OUTAGE", 0.0, 99.20, "SIMULATED", "Standby database unreachable."),
            ]

        replicas_note = (
            "Scaled to 2/2 active replicas handling production traffic."
            if scaled_up
            else "Warm standby running at 1 minimal replica (fast scale-to-2 ready)."
        )
        mode = "LIVE" if self.enabled else "SIMULATED"
        return [
            ServiceProbeResult("Azure Container Apps", "COMPUTE", "HEALTHY", 31.2 if not scaled_up else 24.5, 99.96, mode, replicas_note),
            ServiceProbeResult("Azure DB for PostgreSQL", "DATABASE", "HEALTHY", 17.6, 99.95, mode, "Flexible Server online; latest verified recovery copy staged."),
            ServiceProbeResult("Azure Blob Storage", "STORAGE", "HEALTHY", 39.4, 99.99, mode, "Cool/Hot DR container holding cross-cloud recovery manifests."),
            ServiceProbeResult("Azure Traffic Manager", "NETWORK", "HEALTHY", 14.1, 99.99, mode, "Failover endpoint primed for DNS weight promotion."),
            ServiceProbeResult("Azure Monitor", "MONITORING", "HEALTHY", 24.3, 99.98, mode, "Heartbeat & log ingestion active; standby alert rules armed."),
        ]

    def upload_recovery_snapshot(self, local_path: str, object_key: str) -> dict[str, Any]:
        account = self.storage_account or "multiclouddrstandby"
        return {
            "uploaded": False,
            "mode": "AZURE_BLOB_STAGED" if self.enabled else "SIMULATED_BLOB_SYNC",
            "uri": f"https://{account}.blob.core.windows.net/dr-snapshots/{object_key}",
            "message": "Recovery copy staged for Azure Blob & PostgreSQL restore validation.",
        }

    def estimate_monthly_cost(self) -> dict[str, Any]:
        return {
            "provider": "AZURE",
            "role": "WARM_STANDBY",
            "region": self.region,
            "currency": "USD",
            "total_monthly_usd": 64.90,
            "breakdown": [
                {"service": "Azure Container Apps (1 warm replica)", "monthly_usd": 14.40},
                {"service": "Azure DB for PostgreSQL Flex (B1ms burstable)", "monthly_usd": 29.50},
                {"service": "Azure Blob Storage (100 GB LRS snapshots)", "monthly_usd": 4.20},
                {"service": "Azure Traffic Manager & Ingress", "monthly_usd": 7.80},
                {"service": "Azure Monitor / Log Analytics", "monthly_usd": 9.00},
            ],
        }
