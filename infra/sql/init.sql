-- Multi-Cloud Disaster Recovery and Business Continuity Framework
-- PostgreSQL 16 Schema (shared across AWS RDS Primary and Azure PostgreSQL Standby)

CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    region VARCHAR(60) DEFAULT 'ap-south-1',
    tier VARCHAR(30) DEFAULT 'Enterprise',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS inventory (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(140) NOT NULL,
    category VARCHAR(60) DEFAULT 'Cloud Hardware',
    unit_price NUMERIC(12, 2) NOT NULL,
    stock_qty INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 10,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_number VARCHAR(40) NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    status VARCHAR(30) NOT NULL DEFAULT 'CONFIRMED',
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    cloud_origin VARCHAR(20) NOT NULL DEFAULT 'AWS',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    inventory_id INTEGER NOT NULL REFERENCES inventory(id),
    sku VARCHAR(40) NOT NULL,
    product_name VARCHAR(140) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL,
    line_total NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS cloud_environments (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    provider VARCHAR(40) NOT NULL,
    region VARCHAR(60) NOT NULL,
    role VARCHAR(30) NOT NULL,
    is_active_traffic BOOLEAN DEFAULT FALSE,
    health_status VARCHAR(30) DEFAULT 'HEALTHY',
    compute_service VARCHAR(80) NOT NULL,
    database_service VARCHAR(80) NOT NULL,
    storage_service VARCHAR(80) NOT NULL,
    monitoring_service VARCHAR(80) NOT NULL,
    capacity_percent INTEGER DEFAULT 100,
    monthly_cost_usd NUMERIC(10, 2) DEFAULT 0.00,
    last_checked_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS service_status (
    id SERIAL PRIMARY KEY,
    environment_id INTEGER NOT NULL REFERENCES cloud_environments(id) ON DELETE CASCADE,
    service_name VARCHAR(80) NOT NULL,
    service_type VARCHAR(40) NOT NULL,
    status VARCHAR(30) DEFAULT 'HEALTHY',
    latency_ms NUMERIC(8, 2) DEFAULT 20.0,
    uptime_percent NUMERIC(5, 2) DEFAULT 99.95,
    mode VARCHAR(20) DEFAULT 'SIMULATED',
    details TEXT DEFAULT '',
    observed_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recovery_points (
    id SERIAL PRIMARY KEY,
    point_code VARCHAR(50) NOT NULL UNIQUE,
    source_cloud VARCHAR(20) DEFAULT 'AWS',
    target_cloud VARCHAR(20) DEFAULT 'AZURE',
    snapshot_type VARCHAR(30) DEFAULT 'CROSS_CLOUD_SYNC',
    status VARCHAR(30) DEFAULT 'VERIFIED',
    checksum_sha256 CHAR(64) NOT NULL,
    orders_count INTEGER DEFAULT 0,
    inventory_units INTEGER DEFAULT 0,
    customers_count INTEGER DEFAULT 0,
    total_order_value NUMERIC(12, 2) DEFAULT 0.00,
    size_kb NUMERIC(10, 2) DEFAULT 0.00,
    storage_uri VARCHAR(300) DEFAULT '',
    s3_uploaded BOOLEAN DEFAULT FALSE,
    verified BOOLEAN DEFAULT TRUE,
    notes TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recovery_exercises (
    id SERIAL PRIMARY KEY,
    exercise_code VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(160) NOT NULL,
    scenario VARCHAR(60) DEFAULT 'PRIMARY_REGION_OUTAGE',
    exercise_type VARCHAR(30) DEFAULT 'FAILOVER',
    status VARCHAR(30) DEFAULT 'COMPLETED',
    source_cloud VARCHAR(20) DEFAULT 'AWS',
    target_cloud VARCHAR(20) DEFAULT 'AZURE',
    recovery_point_id INTEGER REFERENCES recovery_points(id),
    target_rto_seconds INTEGER DEFAULT 900,
    measured_rto_seconds NUMERIC(10, 2) DEFAULT 0.00,
    target_rpo_seconds INTEGER DEFAULT 300,
    measured_rpo_seconds NUMERIC(10, 2) DEFAULT 0.00,
    data_loss_orders INTEGER DEFAULT 0,
    validation_passed BOOLEAN DEFAULT FALSE,
    rto_met BOOLEAN DEFAULT TRUE,
    rpo_met BOOLEAN DEFAULT TRUE,
    initiated_by VARCHAR(80) DEFAULT 'DR Operator',
    summary TEXT DEFAULT '',
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS recovery_events (
    id SERIAL PRIMARY KEY,
    exercise_id INTEGER NOT NULL REFERENCES recovery_exercises(id) ON DELETE CASCADE,
    step_order INTEGER NOT NULL,
    phase VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'COMPLETED',
    message TEXT NOT NULL,
    duration_ms INTEGER DEFAULT 0,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS continuity_plans (
    id SERIAL PRIMARY KEY,
    plan_code VARCHAR(30) NOT NULL UNIQUE,
    business_function VARCHAR(120) NOT NULL,
    priority_tier VARCHAR(20) NOT NULL,
    owner VARCHAR(80) NOT NULL,
    rto_target_minutes INTEGER NOT NULL,
    rpo_target_minutes INTEGER NOT NULL,
    primary_cloud VARCHAR(40) DEFAULT 'AWS',
    recovery_cloud VARCHAR(40) DEFAULT 'Azure',
    runbook_steps TEXT NOT NULL,
    communication_channel VARCHAR(120) DEFAULT 'Incident Bridge / Teams / Email',
    last_reviewed_at TIMESTAMPTZ DEFAULT NOW(),
    notes TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_recovery_points_created_at ON recovery_points(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_recovery_exercises_started_at ON recovery_exercises(started_at DESC);
