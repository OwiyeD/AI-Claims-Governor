import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, getClaim, listClaims } from "../api/client";
import type { ClaimBundle, ClaimSummary } from "../api/types";
import StatusPill from "../components/StatusPill";
import ScoreBar from "../components/ScoreBar";

const COMPONENT_LABELS: Record<string, { label: string; weight: number }> = {
  evidence_quality: { label: "Evidence Quality", weight: 25 },
  explainability: { label: "Explainability", weight: 20 },
  policy_compliance: { label: "Policy Compliance", weight: 20 },
  confidence: { label: "Confidence", weight: 15 },
  bias_checks: { label: "Bias Checks", weight: 10 },
  audit_completeness: { label: "Audit Completeness", weight: 10 },
};

const PRIORITY_ICON: Record<string, string> = { HIGH: "🔴", MEDIUM: "🟠", LOW: "🟢" };

export default function DecisionCard() {
  const { claimId } = useParams<{ claimId: string }>();
  const navigate = useNavigate();
  const [claimIds, setClaimIds] = useState<ClaimSummary[]>([]);
  const [bundle, setBundle] = useState<ClaimBundle | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listClaims().then(setClaimIds);
  }, []);

  useEffect(() => {
    if (!claimId) return;
    setError(null);
    setBundle(null);
    getClaim(claimId)
      .then(setBundle)
      .catch((e) => setError(e instanceof ApiError ? e.message : String(e)));
  }, [claimId]);

  if (error) {
    return <div className="rounded-md bg-critical/10 px-4 py-3 text-sm text-critical ring-1 ring-critical/30">{error}</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">📋 Governed Decision Card</h1>
        <p className="text-sm text-neutral-500">
          Doc Section 16.3 / Section 10 — the differentiator: a composite governance view instead of a bare fraud
          score.
        </p>
      </div>

      <select
        className="w-full max-w-md rounded-md border border-neutral-300 px-3 py-2 text-sm"
        value={claimId}
        onChange={(e) => navigate(`/claims/${e.target.value}`)}
      >
        {claimIds.map((c) => (
          <option key={c.claim_id} value={c.claim_id}>
            {c.claim_id}
          </option>
        ))}
      </select>

      {!bundle || !bundle.governance ? (
        <p className="text-neutral-500">Loading…</p>
      ) : (
        <DecisionCardBody bundle={bundle} claimId={claimId!} />
      )}
    </div>
  );
}

function DecisionCardBody({ bundle, claimId }: { bundle: ClaimBundle; claimId: string }) {
  const gov = bundle.governance!;
  const { governance_assessment: assessment, governance_score: score, recommendation } = gov;

  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-3">
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6 md:col-span-2">
          <h2 className="text-lg font-semibold">What conventional tools show vs. what ClaimGov AI shows</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-neutral-500">
                <th className="pb-2 font-medium">What Conventional Tools Show</th>
                <th className="pb-2 font-medium">What ClaimGov AI Shows</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              <tr>
                <td className="py-2">Fraud Score: {bundle.claim.fraud_model.score}%</td>
                <td className="py-2">Decision Confidence: {Math.round(assessment.confidence_threshold.actual * 100)}%</td>
              </tr>
              <tr>
                <td className="py-2 text-neutral-400">—</td>
                <td className="py-2">Evidence Quality: {score.components.evidence_quality}%</td>
              </tr>
              <tr>
                <td className="py-2 text-neutral-400">—</td>
                <td className="py-2">
                  Policy Compliance: <StatusPill label={assessment.policy_compliance.status} />
                </td>
              </tr>
              <tr>
                <td className="py-2 text-neutral-400">—</td>
                <td className="py-2">Explainability: {score.components.explainability}%</td>
              </tr>
              <tr>
                <td className="py-2 text-neutral-400">—</td>
                <td className="py-2">
                  Bias Check: <StatusPill label={assessment.bias_check.status} />
                </td>
              </tr>
              <tr>
                <td className="py-2 text-neutral-400">—</td>
                <td className="py-2">
                  Human Review: <StatusPill label={assessment.human_oversight.status} />
                </td>
              </tr>
            </tbody>
          </table>
          <div className="pt-2 text-3xl font-semibold text-neutral-900">
            {score.overall} <span className="text-base font-normal text-neutral-400">/ 100 Governance Score</span>
          </div>
        </div>

        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
          <h2 className="text-lg font-semibold">Recommendation</h2>
          <p>
            <span className="font-medium">Priority:</span> {PRIORITY_ICON[recommendation.priority]} {recommendation.priority}
          </p>
          <p>
            <span className="font-medium">Action:</span> <code className="rounded bg-neutral-100 px-1.5 py-0.5">{recommendation.action}</code>
          </p>
          <p>
            <span className="font-medium">Confidence:</span> {(recommendation.confidence * 100).toFixed(0)}%
          </p>
          {assessment.human_oversight.status === "REQUIRED" ? (
            <>
              <div className="rounded-md bg-critical/10 px-3 py-2 text-sm text-critical ring-1 ring-critical/30">
                ⚠️ Human review required: {assessment.human_oversight.reason}
              </div>
              <Link to={`/claims/${claimId}/review`} className="inline-block font-medium text-brand hover:underline">
                Go to Human Review →
              </Link>
            </>
          ) : (
            <div className="rounded-md bg-good/10 px-3 py-2 text-sm text-good ring-1 ring-good/30">
              No human review required — governance thresholds met.
            </div>
          )}
        </div>
      </div>

      <div className="space-y-4 rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-lg font-semibold">Governance Scorecard breakdown</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {Object.entries(score.components).map(([key, value]) => (
            <ScoreBar key={key} label={COMPONENT_LABELS[key]?.label ?? key} weight={COMPONENT_LABELS[key]?.weight} value={value} />
          ))}
        </div>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-lg font-semibold">Explanation (simulated generative AI, doc Section 17)</h2>
        <p className="mt-2 rounded-md bg-brand/5 p-3 text-sm text-neutral-700 ring-1 ring-brand/20">{gov.explanation}</p>
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="mb-3 text-lg font-semibold">Evidence Graph</h2>
        <table className="w-full min-w-max text-sm">
          <thead>
            <tr className="text-left text-neutral-500">
              <th className="pb-2 pr-4 font-medium">Category</th>
              <th className="pb-2 pr-4 font-medium">Signal</th>
              <th className="pb-2 pr-4 font-medium">Confidence</th>
              <th className="pb-2 pr-4 font-medium">Provenance</th>
              <th className="pb-2 font-medium">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {bundle.evidence_nodes.map((n, i) => (
              <tr key={i}>
                <td className="py-2 pr-4">{n.category}</td>
                <td className="py-2 pr-4">{n.label}</td>
                <td className="py-2 pr-4 tabular-nums">{n.confidence}</td>
                <td className="py-2 pr-4">{n.provenance}</td>
                <td className="py-2 text-neutral-500">{n.timestamp}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <details className="rounded-lg border border-neutral-200 bg-white p-6">
        <summary className="cursor-pointer text-lg font-semibold">
          Decision-context snapshot (doc Section 11.2 — AI decision reproducibility)
        </summary>
        <pre className="mt-3 max-h-96 overflow-auto rounded-md bg-neutral-100 p-3 text-xs">
          {JSON.stringify(bundle.decision_context, null, 2)}
        </pre>
      </details>
    </div>
  );
}
