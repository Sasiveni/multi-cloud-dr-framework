from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.models.models import CloudEnvironment, Customer, InventoryItem, Order, OrderItem
from app.schemas.schemas import (
    CustomerOut,
    InventoryOut,
    InventoryUpdate,
    OrderCreate,
    OrderOut,
    OrderStatusUpdate,
)

router = APIRouter(prefix="/api/business", tags=["Business Workload (OMS)"])


def _serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "customer_id": order.customer_id,
        "customer_name": order.customer.name if order.customer else None,
        "status": order.status,
        "total_amount": round(float(order.total_amount), 2),
        "cloud_origin": order.cloud_origin,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": order.items,
    }


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    return db.query(Customer).order_by(Customer.id).all()


@router.get("/inventory", response_model=list[InventoryOut])
def list_inventory(db: Session = Depends(get_db)):
    return db.query(InventoryItem).order_by(InventoryItem.sku).all()


@router.patch("/inventory/{inventory_id}", response_model=InventoryOut)
def update_inventory_stock(
    inventory_id: int,
    payload: InventoryUpdate,
    db: Session = Depends(get_db),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    item.stock_qty = payload.stock_qty
    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    return item


@router.get("/orders", response_model=list[OrderOut])
def list_orders(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.customer))
        .order_by(Order.created_at.desc())
    )
    if status:
        q = q.filter(Order.status == status.upper())
    return [_serialize_order(o) for o in q.all()]


@router.post("/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    active_env = (
        db.query(CloudEnvironment)
        .filter(CloudEnvironment.is_active_traffic.is_(True))
        .first()
    )
    cloud_origin = active_env.code if active_env else "AWS"

    now = datetime.now(timezone.utc)
    seq = db.query(Order).count() + 1001
    order = Order(
        order_number=f"ORD-{now.strftime('%Y')}-{seq}",
        customer_id=customer.id,
        status="CONFIRMED",
        total_amount=0.0,
        cloud_origin=cloud_origin,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    total = 0.0
    for line in payload.items:
        inv = db.query(InventoryItem).filter(InventoryItem.id == line.inventory_id).first()
        if not inv:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"Inventory ID {line.inventory_id} not found.")
        if inv.stock_qty < line.quantity:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for {inv.sku} ({inv.stock_qty} available).",
            )
        inv.stock_qty -= line.quantity
        inv.updated_at = now
        line_total = round(float(inv.unit_price) * line.quantity, 2)
        total += line_total
        db.add(OrderItem(
            order_id=order.id,
            inventory_id=inv.id,
            sku=inv.sku,
            product_name=inv.name,
            quantity=line.quantity,
            unit_price=inv.unit_price,
            line_total=line_total,
        ))

    order.total_amount = round(total, 2)
    db.commit()

    refreshed = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.customer))
        .filter(Order.id == order.id)
        .first()
    )
    return _serialize_order(refreshed)


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.customer))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    order.status = payload.status
    order.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.get("/summary")
def business_summary(db: Session = Depends(get_db)):
    orders = db.query(Order).all()
    inventory = db.query(InventoryItem).all()
    customers = db.query(Customer).count()

    total_revenue = round(sum(float(o.total_amount) for o in orders if o.status != "CANCELLED"), 2)
    by_cloud: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for o in orders:
        by_cloud[o.cloud_origin] = by_cloud.get(o.cloud_origin, 0) + 1
        by_status[o.status] = by_status.get(o.status, 0) + 1

    low_stock = [
        {"sku": i.sku, "name": i.name, "stock_qty": i.stock_qty, "reorder_level": i.reorder_level}
        for i in inventory
        if i.stock_qty <= i.reorder_level
    ]

    return {
        "customers_count": customers,
        "orders_count": len(orders),
        "total_transaction_value_usd": total_revenue,
        "total_inventory_units": sum(i.stock_qty for i in inventory),
        "low_stock_items": low_stock,
        "orders_by_cloud": by_cloud,
        "orders_by_status": by_status,
    }
