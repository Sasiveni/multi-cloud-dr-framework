export interface ServiceStatus {
  id: number;
  service_name: string;
  service_type: string;
  status: string;
  latency_ms: number;
  uptime_percent: number;
  mode: string;
  details: string;
  observed_at: string;
}

export interface CloudEnvironment {
  id: number;
  code: string;
  name: string;
  provider: string;
  region: string;
  role: string;
  is_active_traffic: boolean;
  health_status: string;
  compute_service: string;
  database_service: string;
  storage_service: string;
  monitoring_service: string;
  capacity_percent: number;
  monthly_cost_usd: number;
  services: ServiceStatus[];
}

export interface Customer {
  id: number;
  name: string;
  email: string;
  region: string;
  tier: string;
}

export interface InventoryItem {
  id: number;
  sku: string;
  name: string;
  category: string;
  unit_price: number;
  stock_qty: number;
  reorder_level: number;
}

export interface Order {
  id: number;
  order_number: string;
  customer_id: number;
  customer_name?: string;
  status: string;
  total_amount: number;
  cloud_origin: string;
  created_at: string;
}

export interface RecoveryPoint {
  id: number;
  point_code: string;
  source_cloud: string;
  target_cloud: string;
  snapshot_type: string;
  status: string;
  checksum_sha256: string;
  orders_count: number;
  inventory_units: number;
  total_order_value: number;
  s3_uploaded: boolean;
  age_seconds: number;
  created_at: string;
}

export interface RecoveryEvent {
  id: number;
  step_order: number;
  phase: string;
  status: string;
  message: string;
  duration_ms: number;
}

export interface RecoveryExercise {
  id: number;
  exercise_code: string;
  title: string;
  exercise_type: string;
  source_cloud: string;
  target_cloud: string;
  target_rto_seconds: number;
  measured_rto_seconds: number;
  target_rpo_seconds: number;
  measured_rpo_seconds: number;
  data_loss_orders: number;
  validation_passed: boolean;
  rto_met: boolean;
  rpo_met: boolean;
  summary: string;
  started_at: string;
  events: RecoveryEvent[];
}

export interface ContinuityPlan {
  id: number;
  plan_code: string;
  business_function: string;
  priority_tier: string;
  owner: string;
  rto_target_minutes: number;
  rpo_target_minutes: number;
  runbook_steps: string;
  communication_channel: string;
}

export interface OverviewResponse {
  active_environment: string;
  active_environment_name: string;
  target_rto_seconds: number;
  target_rpo_seconds: number;
  latest_rpo_age_seconds: number | null;
  rpo_within_target: boolean;
  latest_recovery_point: string | null;
  last_exercise: {
    exercise_code: string;
    measured_rto_seconds: number;
    rto_met: boolean;
  } | null;
  business_metrics: {
    orders_count: number;
    inventory_units: number;
    total_transaction_value_usd: number;
  };
  aws_connection: {
    connected: boolean;
    mode: string;
    region: string;
    message: string;
  };
  environments: Array<{
    code: string;
    name: string;
    region: string;
    role: string;
    is_active_traffic: boolean;
    health_status: string;
    capacity_percent: number;
    monthly_cost_usd: number;
    services_healthy: number;
    services_total: number;
  }>;
}

export interface ReportsSummary {
  total_exercises: number;
  rto_compliance_percent: number;
  rpo_compliance_percent: number;
  avg_rto_seconds: number;
  avg_rpo_seconds: number;
  total_data_loss_orders: number;
  trend: Array<{
    exercise_code: string;
    exercise_type: string;
    measured_rto_seconds: number;
    measured_rpo_seconds: number;
  }>;
}

export interface CostOverview {
  total_monthly_usd: number;
  active_active_estimated_usd: number;
  estimated_savings_vs_active_active_usd: number;
  warm_standby_ratio_percent: number;
  providers: Array<{
    provider: string;
    role: string;
    total_monthly_usd: number;
    breakdown: Array<{ service: string; monthly_usd: number }>;
  }>;
  optimization_tips: string[];
}
