import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getDashboardMetrics } from "../api/client";
import type { DashboardMetrics } from "../api/types";
import StatusPill from "../components/StatusPill";

const STATUS_COLORS: Record<string, string> = {
  APPROVE: "#0ca30c",
  INVESTIGATE: "#fab219",
  ESCALATE: "#ec835a",
  DENY: "#d03b3b",
};
const SEQUENTIAL_BLUE = "#2a78d6";

const TREND_DATA = [
  { year: "2024", value: 253.0 },
  { year: "2025", value: 193.6 },
];

export default function GovernanceDashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);

  useEffect(() => {
    getDashboardMetrics().then(setMetrics);
  }, []);

  if (!metrics) return <p className="text-neutral-500">Loading…</p>;

  if (metrics.total_claims === 0) {
    return (
      <p className="text-neutral-500">
        No claims processed yet. Go to Submit Claim to run the pipeline on a few mock claims first.
      </p>
    );
  }

  const scoreData = metrics.claims
    .filter((c) => c.governance)
    .map((c) => ({ claim: c.claim_id, score: c.governance!.governance_score.overall }));

  const actionData = Object.entries(metrics.action_breakdown).map(([action, count]) => ({ action, count }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">📊 Governance Dashboard</h1>
        <p className="text-sm text-neutral-500">
          Doc Section 20 — claim volumes, governance health, AI performance trend, and bias monitor.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <KpiTile label="Claims processed" value={metrics.total_claims} />
        <KpiTile label="Avg. Governance Score" value={metrics.average_governance_score ?? "—"} />
        <KpiTile label="Human review required" value={metrics.human_review_required_count} />
        <KpiTile label="Bias check failures" value={metrics.bias_check_fail_count} />
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-lg border border-neutral-200 bg-white p-6">
          <h2 className="mb-4 text-lg font-semibold">Governance Score by claim</h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={scoreData}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e1e0d9" />
              <XAxis dataKey="claim" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="score" name="Governance Score" fill={SEQUENTIAL_BLUE} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="rounded-lg border border-neutral-200 bg-white p-6">
          <h2 className="mb-4 text-lg font-semibold">Recommended action mix</h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={actionData}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e1e0d9" />
              <XAxis dataKey="action" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" name="Count" radius={[4, 4, 0, 0]}>
                {actionData.map((d) => (
                  <Cell key={d.action} fill={STATUS_COLORS[d.action] ?? "#898781"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-lg font-semibold">
          Industry context: AI-averted fraud is declining (Old Mutual East Africa, doc Section 3)
        </h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={TREND_DATA}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e1e0d9" />
            <XAxis dataKey="year" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip formatter={(v) => [`KSh ${v}M`, "Fraud averted"]} />
            <Bar dataKey="value" name="Fraud averted (KSh millions)" fill={SEQUENTIAL_BLUE} radius={[4, 4, 0, 0]} barSize={60}>
              <LabelList dataKey="value" position="top" formatter={((v: number) => `${v}M`) as (value: unknown) => string} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <p className="mt-2 text-xs text-neutral-500">
          KSh 253M averted in 2024 -&gt; KSh 193.6M in 2025, even with 37 new fraud controls added — the gap
          ClaimGov AI's Trust Lifecycle (Section 12) is built to close.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="mb-3 text-lg font-semibold">All claims</h2>
        <table className="w-full min-w-max text-sm">
          <thead>
            <tr className="text-left text-neutral-500">
              <th className="pb-2 pr-4 font-medium">Claim ID</th>
              <th className="pb-2 pr-4 font-medium">Status</th>
              <th className="pb-2 pr-4 font-medium">Governance Score</th>
              <th className="pb-2 pr-4 font-medium">Action</th>
              <th className="pb-2 pr-4 font-medium">Human Review</th>
              <th className="pb-2 font-medium">Bias Check</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {metrics.claims.map((c) => (
              <tr key={c.claim_id}>
                <td className="py-2 pr-4">{c.claim_id}</td>
                <td className="py-2 pr-4">{c.status}</td>
                <td className="py-2 pr-4 tabular-nums">{c.governance?.governance_score.overall ?? "—"}</td>
                <td className="py-2 pr-4">{c.governance && <StatusPill label={c.governance.recommendation.action} />}</td>
                <td className="py-2 pr-4">
                  {c.governance && <StatusPill label={c.governance.governance_assessment.human_oversight.status} />}
                </td>
                <td className="py-2">
                  {c.governance && <StatusPill label={c.governance.governance_assessment.bias_check.status} />}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function KpiTile({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4">
      <div className="text-xs text-neutral-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-neutral-900">{value}</div>
    </div>
  );
}
