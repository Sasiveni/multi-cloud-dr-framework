from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ServiceProbeResult:
    service_name: str
    service_type: str
    status: str  # HEALTHY / DEGRADED / OUTAGE
    latency_ms: float
    uptime_percent: float
    mode: str  # LIVE / SIMULATED
    details: str


class CloudAdapter(ABC):
    """Unified interface for inspecting and coordinating independent cloud providers."""

    provider_code: str
    region: str

    @abstractmethod
    def check_health(self, simulated_outage: bool = False) -> list[ServiceProbeResult]:
        raise NotImplementedError

    @abstractmethod
    def upload_recovery_snapshot(self, local_path: str, object_key: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def estimate_monthly_cost(self) -> dict[str, Any]:
        raise NotImplementedError
