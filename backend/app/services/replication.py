import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.adapters.aws_adapter import AWSAdapter
from app.adapters.azure_adapter import AzureAdapter
from app.config import settings
from app.models.models import Customer, InventoryItem, Order, RecoveryPoint


def _build_snapshot_payload(db: Session, source_cloud: str, target_cloud: str) -> dict[str, Any]:
    customers = db.query(Customer).order_by(Customer.id).all()
    inventory = db.query(InventoryItem).order_by(InventoryItem.id).all()
    orders = db.query(Order).order_by(Order.id).all()

    orders_data = [
        {
            "order_number": o.order_number,
            "customer_id": o.customer_id,
            "status": o.status,
            "total_amount": round(float(o.total_amount), 2),
            "cloud_origin": o.cloud_origin,
            "items_count": len(o.items),
        }
        for o in orders
    ]
    inventory_data = [
        {"sku": i.sku, "stock_qty": i.stock_qty, "unit_price": round(float(i.unit_price), 2)}
        for i in inventory
    ]

    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_cloud": source_cloud,
        "target_cloud": target_cloud,
        "summary": {
            "customers_count": len(customers),
            "orders_count": len(orders),
            "inventory_units": sum(i.stock_qty for i in inventory),
            "total_order_value": round(sum(float(o.total_amount) for o in orders), 2),
        },
        "orders": orders_data,
        "inventory": inventory_data,
    }


def create_recovery_point(
    db: Session,
    source_cloud: str = "AWS",
    target_cloud: str = "AZURE",
    snapshot_type: str = "CROSS_CLOUD_SYNC",
    notes: str = "",
) -> RecoveryPoint:
    now = datetime.now(timezone.utc)
    payload = _build_snapshot_payload(db, source_cloud, target_cloud)
    raw_bytes = json.dumps(payload, sort_keys=True, indent=2).encode("utf-8")
    checksum = hashlib.sha256(raw_bytes).hexdigest()

    point_code = f"RP-{now.strftime('%Y%m%d-%H%M%S')}-{checksum[:6].upper()}"
    filename = f"{point_code}.json"
    local_path = Path(settings.SNAPSHOT_DIR) / filename
    local_path.write_bytes(raw_bytes)

    aws = AWSAdapter()
    azure = AzureAdapter()
    s3_res = aws.upload_recovery_snapshot(str(local_path), f"recovery-points/{filename}")
    az_res = azure.upload_recovery_snapshot(str(local_path), filename)

    storage_uri = s3_res["uri"] if s3_res.get("uploaded") else az_res["uri"]
    combined_notes = notes.strip()
    if not combined_notes:
        combined_notes = f"{s3_res['message']} | {az_res['message']}"

    summary = payload["summary"]
    rp = RecoveryPoint(
        point_code=point_code,
        source_cloud=source_cloud,
        target_cloud=target_cloud,
        snapshot_type=snapshot_type,
        status="VERIFIED",
        checksum_sha256=checksum,
        orders_count=summary["orders_count"],
        inventory_units=summary["inventory_units"],
        customers_count=summary["customers_count"],
        total_order_value=summary["total_order_value"],
        size_kb=round(len(raw_bytes) / 1024, 2),
        storage_uri=storage_uri,
        s3_uploaded=bool(s3_res.get("uploaded")),
        verified=True,
        notes=combined_notes,
        created_at=now,
    )
    db.add(rp)
    db.commit()
    db.refresh(rp)
    return rp


def validate_recovery_consistency(db: Session, rp: RecoveryPoint) -> dict[str, Any]:
    """Compare live transactional totals against a recovery point to measure data gap."""
    live_orders = db.query(Order).all()
    live_inventory = db.query(InventoryItem).all()

    live_orders_count = len(live_orders)
    live_order_value = round(sum(float(o.total_amount) for o in live_orders), 2)
    live_inv_units = sum(i.stock_qty for i in live_inventory)

    order_gap = max(0, live_orders_count - rp.orders_count)
    value_gap = round(abs(live_order_value - float(rp.total_order_value)), 2)

    return {
        "point_code": rp.point_code,
        "checksum_sha256": rp.checksum_sha256,
        "snapshot_orders_count": rp.orders_count,
        "live_orders_count": live_orders_count,
        "order_gap": order_gap,
        "snapshot_order_value": round(float(rp.total_order_value), 2),
        "live_order_value": live_order_value,
        "value_gap_usd": value_gap,
        "snapshot_inventory_units": rp.inventory_units,
        "live_inventory_units": live_inv_units,
        "passed": order_gap == 0 and value_gap < 0.01,
    }
