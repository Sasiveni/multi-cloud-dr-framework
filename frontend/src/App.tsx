import React, { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  Cloud,
  Database,
  DollarSign,
  FileText,
  RefreshCw,
  ShieldAlert,
  ShoppingCart,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from './api';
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

type Page = 'overview' | 'orders' | 'clouds' | 'readiness' | 'drills' | 'continuity' | 'reports' | 'costs';

const navItems: Array<{ id: Page; label: string; icon: React.ReactNode }> = [
  { id: 'overview', label: 'Overview', icon: <Activity size={17} /> },
  { id: 'orders', label: 'Orders & Inventory', icon: <ShoppingCart size={17} /> },
  { id: 'clouds', label: 'Cloud Status', icon: <Cloud size={17} /> },
  { id: 'readiness', label: 'Recovery Readiness', icon: <Database size={17} /> },
  { id: 'drills', label: 'Recovery Drills', icon: <ShieldAlert size={17} /> },
  { id: 'continuity', label: 'Business Continuity', icon: <FileText size={17} /> },
  { id: 'reports', label: 'Reports & Metrics', icon: <BarChart3 size={17} /> },
  { id: 'costs', label: 'Cost Overview', icon: <DollarSign size={17} /> },
];

const fmtMoney = (v: number) => `$${Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`;

export default function App() {
  const [page, setPage] = useState<Page>('overview');
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [clouds, setClouds] = useState<CloudEnvironment[]>([]);
  const [rps, setRps] = useState<RecoveryPoint[]>([]);
  const [exercises, setExercises] = useState<RecoveryExercise[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [plans, setPlans] = useState<ContinuityPlan[]>([]);
  const [reports, setReports] = useState<ReportsSummary | null>(null);
  const [costs, setCosts] = useState<CostOverview | null>(null);
  const [toast, setToast] = useState<string>('');
  const [preSync, setPreSync] = useState<boolean>(true);
  const [ordCust, setOrdCust] = useState<number>(1);
  const [ordItem, setOrdItem] = useState<number>(1);
  const [ordQty, setOrdQty] = useState<number>(1);

  const notify = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(''), 3500);
  };

  const refreshAll = async () => {
    const [ov, cl, rp, ex, od, cu, inv, pl, rep, co] = await Promise.all([
      api.overview(),
      api.clouds(),
      api.recoveryPoints(),
      api.exercises(),
      api.orders(),
      api.customers(),
      api.inventory(),
      api.plans(),
      api.reports(),
      api.costs(),
    ]);
    setOverview(ov);
    setClouds(cl);
    setRps(rp);
    setExercises(ex);
    setOrders(od);
    setCustomers(cu);
    setInventory(inv);
    setPlans(pl);
    setReports(rep);
    setCosts(co);
    if (cu.length && !ordCust) setOrdCust(cu[0].id);
    if (inv.length && !ordItem) setOrdItem(inv[0].id);
  };

  useEffect(() => {
    refreshAll().catch((e) => notify(`API error: ${e.message}`));
  }, []);

  const handleFailover = async () => {
    const ex = await api.failover('PRIMARY_REGION_OUTAGE', preSync);
    notify(`Failover ${ex.exercise_code} completed in ${ex.measured_rto_seconds}s`);
    await refreshAll();
  };

  const handleFailback = async () => {
    const ex = await api.failback();
    notify(`Failback ${ex.exercise_code} completed in ${ex.measured_rto_seconds}s`);
    await refreshAll();
  };

  const handleBackup = async () => {
    const rp = await api.createRecoveryPoint();
    notify(`Verified snapshot created: ${rp.point_code}`);
    await refreshAll();
  };

  const handleOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    const ord = await api.createOrder(ordCust, ordItem, ordQty);
    notify(`Created ${ord.order_number} on ${ord.cloud_origin}`);
    await refreshAll();
  };

  return (
    <div className="flex min-h-screen">
      <aside className="fixed inset-y-0 left-0 w-64 bg-[#081524] border-r border-navy-700 p-4 flex flex-col">
        <div className="pb-4 mb-4 border-b border-navy-700">
          <div className="text-[10px] font-bold tracking-widest uppercase text-sky-400">Capstone • Cloud Resilience</div>
          <h1 className="text-base font-bold mt-1 leading-snug">Multi-Cloud DR &amp; Continuity</h1>
          <div className="text-xs text-slate-400 mt-1">AWS Primary ⇄ Azure Standby</div>
        </div>
        <nav className="space-y-1 flex-1">
          {navItems.map((n) => (
            <button
              key={n.id}
              onClick={() => setPage(n.id)}
              className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm transition ${
                page === n.id
                  ? 'bg-sky-500/15 border border-sky-400/40 text-white font-semibold'
                  : 'text-slate-400 hover:bg-navy-900 hover:text-slate-100 border border-transparent'
              }`}
            >
              {n.icon}
              {n.label}
            </button>
          ))}
        </nav>
        <div className="pt-3 border-t border-navy-700 text-[11px] text-slate-400">
          Target SLA: RTO 15m • RPO 5m
        </div>
      </aside>

      <main className="ml-64 flex-1 p-7 max-w-[1400px]">
        <header className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-2xl font-bold capitalize">{navItems.find((n) => n.id === page)?.label}</h2>
            <p className="text-sm text-slate-400">Multi-cloud disaster recovery orchestration &amp; business continuity telemetry.</p>
          </div>
          <div className="flex items-center gap-2.5">
            {overview && (
              <span className="px-3 py-1.5 rounded-full text-xs font-semibold border border-navy-700 bg-navy-900">
                Active Cloud: <strong className={overview.active_environment === 'AWS' ? 'text-amber-400' : 'text-emerald-400'}>{overview.active_environment}</strong>
              </span>
            )}
            <button onClick={handleBackup} className="px-3 py-2 rounded-lg text-xs font-semibold bg-navy-800 border border-navy-700 hover:border-sky-400">
              Sync Recovery Copy
            </button>
            <button onClick={() => refreshAll()} className="px-3 py-2 rounded-lg text-xs font-semibold bg-navy-800 border border-navy-700 hover:border-sky-400 flex items-center gap-1.5">
              <RefreshCw size={13} /> Refresh
            </button>
          </div>
        </header>

        {page === 'overview' && overview && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700">
                <div className="text-xs uppercase text-slate-400">Active Cloud</div>
                <div className={`text-2xl font-extrabold mt-1 ${overview.active_environment === 'AWS' ? 'text-amber-400' : 'text-emerald-400'}`}>{overview.active_environment}</div>
                <div className="text-xs text-slate-400 mt-1">{overview.active_environment_name}</div>
              </div>
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700">
                <div className="text-xs uppercase text-slate-400">Latest RPO Age</div>
                <div className="text-2xl font-extrabold mt-1 text-emerald-400">{overview.latest_rpo_age_seconds ?? 0}s</div>
                <div className="text-xs text-slate-400 mt-1">Target ≤ {overview.target_rpo_seconds}s</div>
              </div>
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700">
                <div className="text-xs uppercase text-slate-400">Last Measured RTO</div>
                <div className="text-2xl font-extrabold mt-1 text-emerald-400">{overview.last_exercise?.measured_rto_seconds ?? 0}s</div>
                <div className="text-xs text-slate-400 mt-1">Target ≤ {overview.target_rto_seconds}s</div>
              </div>
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700">
                <div className="text-xs uppercase text-slate-400">Order Volume</div>
                <div className="text-2xl font-extrabold mt-1 text-sky-400">{fmtMoney(overview.business_metrics.total_transaction_value_usd)}</div>
                <div className="text-xs text-slate-400 mt-1">{overview.business_metrics.orders_count} orders</div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {overview.environments.map((env) => (
                <div key={env.code} className={`rounded-xl p-5 bg-navy-800 border ${env.health_status === 'OUTAGE' ? 'border-red-500/70' : env.code === 'AWS' ? 'border-amber-500/40' : 'border-emerald-500/40'}`}>
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-xs uppercase text-slate-400">{env.role}</div>
                      <h3 className="text-lg font-bold">{env.name} ({env.region})</h3>
                    </div>
                    <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${env.health_status === 'HEALTHY' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'}`}>
                      {env.health_status}
                    </span>
                  </div>
                  <div className="mt-3 text-sm text-slate-300">
                    Healthy: {env.services_healthy}/{env.services_total} • Capacity: {env.capacity_percent}% • {fmtMoney(env.monthly_cost_usd)}/mo
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {page === 'orders' && (
          <div className="space-y-4">
            <form onSubmit={handleOrder} className="rounded-xl p-5 bg-navy-800 border border-navy-700 flex flex-wrap gap-3 items-end">
              <div className="flex-1 min-w-[180px]">
                <label className="block text-xs text-slate-400 mb-1">Customer</label>
                <select value={ordCust} onChange={(e) => setOrdCust(Number(e.target.value))} className="w-full bg-navy-950 border border-navy-700 rounded-lg px-3 py-2 text-sm">
                  {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="flex-1 min-w-[220px]">
                <label className="block text-xs text-slate-400 mb-1">Inventory Item</label>
                <select value={ordItem} onChange={(e) => setOrdItem(Number(e.target.value))} className="w-full bg-navy-950 border border-navy-700 rounded-lg px-3 py-2 text-sm">
                  {inventory.map((i) => <option key={i.id} value={i.id}>{i.sku} - {i.name} ({i.stock_qty})</option>)}
                </select>
              </div>
              <div className="w-24">
                <label className="block text-xs text-slate-400 mb-1">Qty</label>
                <input type="number" min={1} value={ordQty} onChange={(e) => setOrdQty(Number(e.target.value))} className="w-full bg-navy-950 border border-navy-700 rounded-lg px-3 py-2 text-sm" />
              </div>
              <button className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-sm font-semibold">Place Order</button>
            </form>

            <div className="rounded-xl p-5 bg-navy-800 border border-navy-700 overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="text-left text-xs uppercase text-slate-400 border-b border-navy-700"><th className="py-2">Order</th><th>Customer</th><th>Cloud</th><th>Total</th><th>Status</th></tr></thead>
                <tbody>
                  {orders.map((o) => (
                    <tr key={o.id} className="border-b border-navy-700/40">
                      <td className="py-2 font-mono text-xs">{o.order_number}</td>
                      <td>{o.customer_name}</td>
                      <td><span className={o.cloud_origin === 'AWS' ? 'text-amber-400 font-semibold' : 'text-emerald-400 font-semibold'}>{o.cloud_origin}</span></td>
                      <td className="font-semibold">{fmtMoney(o.total_amount)}</td>
                      <td>{o.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {page === 'clouds' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {clouds.map((c) => (
              <div key={c.id} className="rounded-xl p-5 bg-navy-800 border border-navy-700">
                <h3 className="text-lg font-bold mb-3">{c.name} ({c.region})</h3>
                <div className="space-y-2">
                  {c.services.map((s) => (
                    <div key={s.id} className="flex justify-between items-center p-2.5 rounded-lg bg-navy-950/60 border border-navy-700/60 text-sm">
                      <div>
                        <div className="font-semibold">{s.service_name}</div>
                        <div className="text-xs text-slate-400">{s.details}</div>
                      </div>
                      <span className={`text-xs font-bold ${s.status === 'HEALTHY' ? 'text-emerald-400' : 'text-red-400'}`}>{s.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {page === 'readiness' && (
          <div className="rounded-xl p-5 bg-navy-800 border border-navy-700 overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-slate-400 border-b border-navy-700"><th className="py-2">Point</th><th>Flow</th><th>Age</th><th>Orders</th><th>SHA-256</th><th>S3</th></tr></thead>
              <tbody>
                {rps.map((r) => (
                  <tr key={r.id} className="border-b border-navy-700/40">
                    <td className="py-2 font-mono text-xs">{r.point_code}</td>
                    <td>{r.source_cloud} → {r.target_cloud}</td>
                    <td>{r.age_seconds}s</td>
                    <td>{r.orders_count} ({fmtMoney(r.total_order_value)})</td>
                    <td className="font-mono text-xs">{r.checksum_sha256.slice(0, 12)}…</td>
                    <td>{r.s3_uploaded ? 'LIVE S3' : 'LOCAL'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {page === 'drills' && (
          <div className="space-y-4">
            <div className="rounded-xl p-5 bg-navy-800 border border-navy-700 flex flex-wrap items-center gap-4">
              <label className="text-sm flex items-center gap-2 text-slate-300">
                <input type="checkbox" checked={preSync} onChange={(e) => setPreSync(e.target.checked)} />
                Run pre-failover sync (zero data loss)
              </label>
              <button onClick={handleFailover} className="px-4 py-2 rounded-lg bg-red-600/80 hover:bg-red-600 text-sm font-semibold">Simulate AWS Outage &amp; Failover</button>
              <button onClick={handleFailback} className="px-4 py-2 rounded-lg bg-emerald-600/80 hover:bg-emerald-600 text-sm font-semibold">Return to AWS Primary</button>
            </div>
            {exercises.map((ex) => (
              <div key={ex.id} className="rounded-xl p-5 bg-navy-800 border border-navy-700">
                <div className="flex flex-wrap justify-between gap-2">
                  <h3 className="font-bold">{ex.exercise_code}: {ex.title}</h3>
                  <div className="text-xs font-semibold text-emerald-300">RTO {ex.measured_rto_seconds}s • RPO {ex.measured_rpo_seconds}s • Loss {ex.data_loss_orders}</div>
                </div>
                <p className="text-sm text-slate-400 mt-1">{ex.summary}</p>
              </div>
            ))}
          </div>
        )}

        {page === 'continuity' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {plans.map((p) => (
              <div key={p.id} className="rounded-xl p-5 bg-navy-800 border border-navy-700">
                <div className="flex justify-between">
                  <h3 className="font-bold">{p.plan_code} — {p.business_function}</h3>
                  <span className="text-xs font-bold text-amber-300">{p.priority_tier}</span>
                </div>
                <div className="text-xs text-slate-400 mt-1">Owner: {p.owner} • RTO {p.rto_target_minutes}m • RPO {p.rpo_target_minutes}m</div>
                <pre className="mt-3 text-xs text-slate-300 whitespace-pre-wrap bg-navy-950/60 p-3 rounded-lg border border-navy-700/60">{p.runbook_steps}</pre>
              </div>
            ))}
          </div>
        )}

        {page === 'reports' && reports && (
          <div className="rounded-xl p-5 bg-navy-800 border border-navy-700">
            <div className="flex justify-between items-center mb-4">
              <h3 className="font-bold">Measured RTO &amp; RPO Across Exercises</h3>
              <a href="/api/reports/export/csv" className="px-3 py-1.5 rounded-lg bg-sky-600 text-xs font-semibold">Export CSV</a>
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reports.trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e3a5f" />
                  <XAxis dataKey="exercise_code" stroke="#8aa4c2" fontSize={12} />
                  <YAxis stroke="#8aa4c2" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: '#0c1b2d', borderColor: '#1e3a5f' }} />
                  <Bar dataKey="measured_rto_seconds" name="RTO (s)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="measured_rpo_seconds" name="RPO (s)" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {page === 'costs' && costs && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700"><div className="text-xs text-slate-400">Warm Standby Total</div><div className="text-2xl font-bold text-sky-400">{fmtMoney(costs.total_monthly_usd)}/mo</div></div>
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700"><div className="text-xs text-slate-400">Active-Active Baseline</div><div className="text-2xl font-bold text-slate-300">{fmtMoney(costs.active_active_estimated_usd)}/mo</div></div>
              <div className="rounded-xl p-4 bg-navy-800 border border-navy-700"><div className="text-xs text-slate-400">Monthly Savings</div><div className="text-2xl font-bold text-emerald-400">{fmtMoney(costs.estimated_savings_vs_active_active_usd)}/mo</div></div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {costs.providers.map((p) => (
                <div key={p.provider} className="rounded-xl p-5 bg-navy-800 border border-navy-700">
                  <div className="flex justify-between font-bold mb-3"><span>{p.provider} ({p.role})</span><span>{fmtMoney(p.total_monthly_usd)}/mo</span></div>
                  {p.breakdown.map((b) => (
                    <div key={b.service} className="flex justify-between text-sm py-1.5 border-b border-navy-700/40">
                      <span className="text-slate-300">{b.service}</span>
                      <span className="font-mono">{fmtMoney(b.monthly_usd)}</span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>
        )}
      </main>

      {toast && (
        <div className="fixed right-6 bottom-6 bg-navy-900 border border-sky-400 text-white px-4 py-3 rounded-xl text-sm font-semibold shadow-2xl">
          {toast}
        </div>
      )}
    </div>
  );
}
