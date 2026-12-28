def test_health_and_dashboard_served(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    dash = client.get("/")
    assert dash.status_code == 200
    assert "Multi-Cloud" in dash.text


def test_overview_seeded_state(client):
    r = client.get("/api/status/overview")
    assert r.status_code == 200
    data = r.json()
    assert data["active_environment"] == "AWS"
    assert data["business_metrics"]["orders_count"] >= 5
    assert data["latest_recovery_point"] is not None
    assert len(data["environments"]) == 2


def test_create_order_deducts_inventory_and_tracks_gap(client):
    inv_before = client.get("/api/business/inventory").json()
    target_item = inv_before[0]
    customers = client.get("/api/business/customers").json()

    resp = client.post(
        "/api/business/orders",
        json={
            "customer_id": customers[0]["id"],
            "items": [{"inventory_id": target_item["id"], "quantity": 2}],
        },
    )
    assert resp.status_code == 201
    created = resp.json()
    assert created["cloud_origin"] == "AWS"
    assert created["total_amount"] == round(target_item["unit_price"] * 2, 2)

    inv_after = client.get("/api/business/inventory").json()
    after_item = next(i for i in inv_after if i["id"] == target_item["id"])
    assert after_item["stock_qty"] == target_item["stock_qty"] - 2

    # Latest recovery point was taken before this order -> should detect gap of 1 order
    rps = client.get("/api/status/recovery-points").json()
    val = client.get(f"/api/status/recovery-points/{rps[0]['id']}/validate").json()
    assert val["order_gap"] == 1
    assert val["passed"] is False

    # Creating a fresh recovery point closes the gap
    new_rp = client.post("/api/status/recovery-points").json()
    assert new_rp["verified"] is True
    val2 = client.get(f"/api/status/recovery-points/{new_rp['id']}/validate").json()
    assert val2["order_gap"] == 0
    assert val2["passed"] is True


def test_full_failover_and_failback_lifecycle(client):
    # 1. Failover AWS -> Azure
    fo = client.post(
        "/api/exercises/failover",
        json={
            "scenario": "PRIMARY_REGION_OUTAGE",
            "initiated_by": "Pytest SRE",
            "simulate_outage": True,
            "force_backup_before_failover": True,
        },
    )
    assert fo.status_code == 201
    ex = fo.json()
    assert ex["source_cloud"] == "AWS"
    assert ex["target_cloud"] == "AZURE"
    assert ex["rto_met"] is True
    assert ex["validation_passed"] is True
    assert ex["data_loss_orders"] == 0
    assert len(ex["events"]) == 6

    ov = client.get("/api/status/overview").json()
    assert ov["active_environment"] == "AZURE"

    # 2. Place an order while running on Azure standby
    inv = client.get("/api/business/inventory").json()[0]
    cust = client.get("/api/business/customers").json()[0]
    az_order = client.post(
        "/api/business/orders",
        json={"customer_id": cust["id"], "items": [{"inventory_id": inv["id"], "quantity": 1}]},
    )
    assert az_order.status_code == 201
    assert az_order.json()["cloud_origin"] == "AZURE"

    # 3. Return-to-primary Azure -> AWS
    fb = client.post("/api/exercises/failback", json={"initiated_by": "Pytest SRE"})
    assert fb.status_code == 201
    fb_data = fb.json()
    assert fb_data["exercise_type"] == "FAILBACK"
    assert fb_data["validation_passed"] is True

    ov_after = client.get("/api/status/overview").json()
    assert ov_after["active_environment"] == "AWS"


def test_continuity_plan_crud_and_csv_report(client):
    plans = client.get("/api/continuity/plans").json()
    assert len(plans) >= 4

    new_plan = client.post(
        "/api/continuity/plans",
        json={
            "plan_code": "BCP-999",
            "business_function": "Partner Webhook Gateway",
            "priority_tier": "P1-High",
            "owner": "SRE Team",
            "rto_target_minutes": 30,
            "rpo_target_minutes": 10,
            "runbook_steps": "1. Validate queue depth.\n2. Promote Azure endpoint.",
        },
    )
    assert new_plan.status_code == 201

    rep = client.get("/api/reports/summary")
    assert rep.status_code == 200
    assert rep.json()["total_exercises"] >= 1

    csv_resp = client.get("/api/reports/export/csv")
    assert csv_resp.status_code == 200
    assert "exercise_code" in csv_resp.text


def test_cost_overview(client):
    c = client.get("/api/status/costs")
    assert c.status_code == 200
    body = c.json()
    assert body["total_monthly_usd"] > 0
    assert body["estimated_savings_vs_active_active_usd"] > 0
