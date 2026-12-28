import type {
  CloudEnvironment,
  ContinuityPlan,
  CostOverview,
  Customer,
  InventoryItem,
  Order,
  OverviewResponse,
  RecoveryExercise,
  RecoveryPoint,
  ReportsSummary,
} from './types';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  overview: () => request<OverviewResponse>('/api/status/overview'),
  clouds: () => request<CloudEnvironment[]>('/api/status/clouds'),
  recoveryPoints: () => request<RecoveryPoint[]>('/api/status/recovery-points'),
  createRecoveryPoint: () => request<RecoveryPoint>('/api/status/recovery-points', { method: 'POST' }),
  exercises: () => request<RecoveryExercise[]>('/api/exercises'),
  failover: (scenario: string, preSync: boolean) =>
    request<RecoveryExercise>('/api/exercises/failover', {
      method: 'POST',
      body: JSON.stringify({
        scenario,
        simulate_outage: true,
        force_backup_before_failover: preSync,
        initiated_by: 'React DR Dashboard',
      }),
    }),
  failback: () =>
    request<RecoveryExercise>('/api/exercises/failback', {
      method: 'POST',
      body: JSON.stringify({ initiated_by: 'React DR Dashboard' }),
    }),
  orders: () => request<Order[]>('/api/business/orders'),
  customers: () => request<Customer[]>('/api/business/customers'),
  inventory: () => request<InventoryItem[]>('/api/business/inventory'),
  createOrder: (customer_id: number, inventory_id: number, quantity: number) =>
    request<Order>('/api/business/orders', {
      method: 'POST',
      body: JSON.stringify({ customer_id, items: [{ inventory_id, quantity }] }),
    }),
  plans: () => request<ContinuityPlan[]>('/api/continuity/plans'),
  reports: () => request<ReportsSummary>('/api/reports/summary'),
  costs: () => request<CostOverview>('/api/status/costs'),
};
