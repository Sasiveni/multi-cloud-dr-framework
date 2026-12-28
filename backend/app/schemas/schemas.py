from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# -------- Customers & Inventory --------
class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    region: str
    tier: str
    created_at: datetime


class InventoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    category: str
    unit_price: float
    stock_qty: int
    reorder_level: int
    updated_at: Optional[datetime] = None


class InventoryUpdate(BaseModel):
    stock_qty: int = Field(ge=0)


# -------- Orders --------
class OrderItemCreate(BaseModel):
    inventory_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_id: int
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderStatusUpdate(BaseModel):
    status: str = Field(pattern="^(PENDING|CONFIRMED|PROCESSING|SHIPPED|DELIVERED|CANCELLED)$")


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    inventory_id: int
    sku: str
    product_name: str
    quantity: int
    unit_price: float
    line_total: float


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_number: str
    customer_id: int
    customer_name: Optional[str] = None
    status: str
    total_amount: float
    cloud_origin: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    items: list[OrderItemOut] = []


# -------- Cloud & Recovery --------
class ServiceStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    service_name: str
    service_type: str
    status: str
    latency_ms: float
    uptime_percent: float
    mode: str
    details: str
    observed_at: datetime


class CloudEnvironmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    provider: str
    region: str
    role: str
    is_active_traffic: bool
    health_status: str
    compute_service: str
    database_service: str
    storage_service: str
    monitoring_service: str
    capacity_percent: int
    monthly_cost_usd: float
    last_checked_at: datetime
    services: list[ServiceStatusOut] = []


class RecoveryPointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    point_code: str
    source_cloud: str
    target_cloud: str
    snapshot_type: str
    status: str
    checksum_sha256: str
    orders_count: int
    inventory_units: int
    customers_count: int
    total_order_value: float
    size_kb: float
    storage_uri: str
    s3_uploaded: bool
    verified: bool
    notes: str
    created_at: datetime
    age_seconds: Optional[float] = None


class RecoveryEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    step_order: int
    phase: str
    status: str
    message: str
    duration_ms: int
    timestamp: datetime


class RecoveryExerciseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    exercise_code: str
    title: str
    scenario: str
    exercise_type: str
    status: str
    source_cloud: str
    target_cloud: str
    recovery_point_id: Optional[int] = None
    target_rto_seconds: int
    measured_rto_seconds: float
    target_rpo_seconds: int
    measured_rpo_seconds: float
    data_loss_orders: int
    validation_passed: bool
    rto_met: bool
    rpo_met: bool
    initiated_by: str
    summary: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    events: list[RecoveryEventOut] = []


class StartExerciseRequest(BaseModel):
    title: Optional[str] = None
    scenario: str = "PRIMARY_REGION_OUTAGE"
    initiated_by: str = "DR Operator"
    simulate_outage: bool = True
    force_backup_before_failover: bool = False


class FailbackRequest(BaseModel):
    initiated_by: str = "DR Operator"
    notes: Optional[str] = None


# -------- Continuity Plans --------
class ContinuityPlanCreate(BaseModel):
    plan_code: str
    business_function: str
    priority_tier: str
    owner: str
    rto_target_minutes: int = Field(gt=0)
    rpo_target_minutes: int = Field(ge=0)
    primary_cloud: str = "AWS"
    recovery_cloud: str = "Azure"
    runbook_steps: str
    communication_channel: str = "Incident Bridge / Teams / Email"
    notes: str = ""


class ContinuityPlanUpdate(BaseModel):
    owner: Optional[str] = None
    priority_tier: Optional[str] = None
    rto_target_minutes: Optional[int] = None
    rpo_target_minutes: Optional[int] = None
    runbook_steps: Optional[str] = None
    notes: Optional[str] = None


class ContinuityPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    plan_code: str
    business_function: str
    priority_tier: str
    owner: str
    rto_target_minutes: int
    rpo_target_minutes: int
    primary_cloud: str
    recovery_cloud: str
    runbook_steps: str
    communication_channel: str
    last_reviewed_at: datetime
    notes: str
