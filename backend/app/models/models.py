from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False, index=True)
    region = Column(String(60), default="ap-south-1")
    tier = Column(String(30), default="Enterprise")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    orders = relationship("Order", back_populates="customer")


class InventoryItem(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False)
    category = Column(String(60), default="Cloud Hardware")
    unit_price = Column(Float, nullable=False)
    stock_qty = Column(Integer, nullable=False, default=0)
    reorder_level = Column(Integer, nullable=False, default=10)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(40), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    status = Column(String(30), nullable=False, default="CONFIRMED")
    total_amount = Column(Float, nullable=False, default=0.0)
    cloud_origin = Column(String(20), nullable=False, default="AWS")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False)
    sku = Column(String(40), nullable=False)
    product_name = Column(String(140), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")


class CloudEnvironment(Base):
    __tablename__ = "cloud_environments"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)  # AWS / AZURE
    name = Column(String(100), nullable=False)
    provider = Column(String(40), nullable=False)
    region = Column(String(60), nullable=False)
    role = Column(String(30), nullable=False)  # PRIMARY / WARM_STANDBY
    is_active_traffic = Column(Boolean, default=False)
    health_status = Column(String(30), default="HEALTHY")  # HEALTHY / DEGRADED / OUTAGE
    compute_service = Column(String(80), nullable=False)
    database_service = Column(String(80), nullable=False)
    storage_service = Column(String(80), nullable=False)
    monitoring_service = Column(String(80), nullable=False)
    capacity_percent = Column(Integer, default=100)
    monthly_cost_usd = Column(Float, default=0.0)
    last_checked_at = Column(DateTime(timezone=True), default=utcnow)

    services = relationship("ServiceStatus", back_populates="environment", cascade="all, delete-orphan")


class ServiceStatus(Base):
    __tablename__ = "service_status"

    id = Column(Integer, primary_key=True, index=True)
    environment_id = Column(Integer, ForeignKey("cloud_environments.id", ondelete="CASCADE"), nullable=False)
    service_name = Column(String(80), nullable=False)
    service_type = Column(String(40), nullable=False)  # COMPUTE / DATABASE / STORAGE / NETWORK / MONITORING
    status = Column(String(30), default="HEALTHY")
    latency_ms = Column(Float, default=20.0)
    uptime_percent = Column(Float, default=99.95)
    mode = Column(String(20), default="SIMULATED")  # LIVE / SIMULATED
    details = Column(Text, default="")
    observed_at = Column(DateTime(timezone=True), default=utcnow)

    environment = relationship("CloudEnvironment", back_populates="services")


class RecoveryPoint(Base):
    __tablename__ = "recovery_points"

    id = Column(Integer, primary_key=True, index=True)
    point_code = Column(String(50), unique=True, nullable=False, index=True)
    source_cloud = Column(String(20), default="AWS")
    target_cloud = Column(String(20), default="AZURE")
    snapshot_type = Column(String(30), default="CROSS_CLOUD_SYNC")
    status = Column(String(30), default="VERIFIED")  # VERIFIED / IN_PROGRESS / FAILED
    checksum_sha256 = Column(String(64), nullable=False)
    orders_count = Column(Integer, default=0)
    inventory_units = Column(Integer, default=0)
    customers_count = Column(Integer, default=0)
    total_order_value = Column(Float, default=0.0)
    size_kb = Column(Float, default=0.0)
    storage_uri = Column(String(300), default="")
    s3_uploaded = Column(Boolean, default=False)
    verified = Column(Boolean, default=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class RecoveryExercise(Base):
    __tablename__ = "recovery_exercises"

    id = Column(Integer, primary_key=True, index=True)
    exercise_code = Column(String(40), unique=True, nullable=False, index=True)
    title = Column(String(160), nullable=False)
    scenario = Column(String(60), default="PRIMARY_REGION_OUTAGE")
    exercise_type = Column(String(30), default="FAILOVER")  # FAILOVER / FAILBACK / BACKUP_VERIFY
    status = Column(String(30), default="COMPLETED")  # RUNNING / COMPLETED / FAILED
    source_cloud = Column(String(20), default="AWS")
    target_cloud = Column(String(20), default="AZURE")
    recovery_point_id = Column(Integer, ForeignKey("recovery_points.id"), nullable=True)
    target_rto_seconds = Column(Integer, default=900)
    measured_rto_seconds = Column(Float, default=0.0)
    target_rpo_seconds = Column(Integer, default=300)
    measured_rpo_seconds = Column(Float, default=0.0)
    data_loss_orders = Column(Integer, default=0)
    validation_passed = Column(Boolean, default=False)
    rto_met = Column(Boolean, default=True)
    rpo_met = Column(Boolean, default=True)
    initiated_by = Column(String(80), default="DR Operator")
    summary = Column(Text, default="")
    started_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    events = relationship("RecoveryEvent", back_populates="exercise", cascade="all, delete-orphan")


class RecoveryEvent(Base):
    __tablename__ = "recovery_events"

    id = Column(Integer, primary_key=True, index=True)
    exercise_id = Column(Integer, ForeignKey("recovery_exercises.id", ondelete="CASCADE"), nullable=False)
    step_order = Column(Integer, nullable=False)
    phase = Column(String(50), nullable=False)  # DETECTION / ISOLATION / RESTORE / SCALE / DNS_SWITCH / VALIDATION / FAILBACK
    status = Column(String(20), default="COMPLETED")  # COMPLETED / WARNING / FAILED
    message = Column(Text, nullable=False)
    duration_ms = Column(Integer, default=0)
    timestamp = Column(DateTime(timezone=True), default=utcnow)

    exercise = relationship("RecoveryExercise", back_populates="events")


class ContinuityPlan(Base):
    __tablename__ = "continuity_plans"

    id = Column(Integer, primary_key=True, index=True)
    plan_code = Column(String(30), unique=True, nullable=False)
    business_function = Column(String(120), nullable=False)
    priority_tier = Column(String(20), nullable=False)  # P0-Critical / P1-High / P2-Medium
    owner = Column(String(80), nullable=False)
    rto_target_minutes = Column(Integer, nullable=False)
    rpo_target_minutes = Column(Integer, nullable=False)
    primary_cloud = Column(String(40), default="AWS")
    recovery_cloud = Column(String(40), default="Azure")
    runbook_steps = Column(Text, nullable=False)
    communication_channel = Column(String(120), default="Incident Bridge / Teams / Email")
    last_reviewed_at = Column(DateTime(timezone=True), default=utcnow)
    notes = Column(Text, default="")
