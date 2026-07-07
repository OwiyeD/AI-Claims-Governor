import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, getClaim, submitOverride } from "../api/client";
import type { AuditEntry, ClaimBundle } from "../api/types";

const ROLES = ["claims_officer", "senior_investigator", "manager"];
const ACTIONS = ["APPROVE", "DENY", "ESCALATE"];

export default function HumanReview() {
  const { claimId } = useParams<{ claimId: string }>();
  const [bundle, setBundle] = useState<ClaimBundle | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [reviewerName, setReviewerName] = useState("J. Otieno");
  const [reviewerRole, setReviewerRole] = useState(ROLES[0]);
  const [action, setAction] = useState(ACTIONS[0]);
  const [managerApproved, setManagerApproved] = useState(false);
  const [justification, setJustification] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [entry, setEntry] = useState<AuditEntry | null>(null);

  useEffect(() => {
    if (!claimId) return;
    getClaim(claimId)
      .then(setBundle)
      .catch((e) => setLoadError(e instanceof ApiError ? e.message : String(e)));
  }, [claimId]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!claimId) return;
    setSubmitting(true);
    setSubmitError(null);
    setEntry(null);
    try {
      const result = await submitOverride(claimId, {
        reviewer_name: reviewerName,
        reviewer_role: reviewerRole,
        action,
        justification,
        manager_approved: managerApproved,
      });
      setEntry(result);
    } catch (e) {
      setSubmitError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setSubmitting(false);
    }
  }

  if (loadError) {
    return <div className="rounded-md bg-critical/10 px-4 py-3 text-sm text-critical ring-1 ring-critical/30">{loadError}</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">🧑‍⚖️ Human Review &amp; Override Governance</h1>
        <p className="text-sm text-neutral-500">
          Doc Section 11.1 — 42% of Old Mutual's disclosed fraud losses originated internally. Every human override
          is intercepted, justified, and logged.
        </p>
      </div>

      {bundle?.governance && (
        <div className="rounded-lg border border-neutral-200 bg-white p-6">
          <h2 className="text-lg font-semibold">Governed recommendation for {claimId}</h2>
          <div className="mt-3 grid grid-cols-3 gap-4 text-center">
            <div>
              <div className="text-xs text-neutral-500">Priority</div>
              <div className="text-xl font-semibold">{bundle.governance.recommendation.priority}</div>
            </div>
            <div>
              <div className="text-xs text-neutral-500">System recommendation</div>
              <div className="text-xl font-semibold">{bundle.governance.recommendation.action}</div>
            </div>
            <div>
              <div className="text-xs text-neutral-500">Governance Score</div>
              <div className="text-xl font-semibold">{bundle.governance.governance_score.overall}</div>
            </div>
          </div>
          {bundle.governance.governance_assessment.human_oversight.status === "REQUIRED" ? (
            <div className="mt-4 rounded-md bg-critical/10 px-3 py-2 text-sm text-critical ring-1 ring-critical/30">
              Human review required: {bundle.governance.governance_assessment.human_oversight.reason}
            </div>
          ) : (
            <div className="mt-4 rounded-md bg-good/10 px-3 py-2 text-sm text-good ring-1 ring-good/30">
              System recommends auto-processing. A reviewer may still override with justification.
            </div>
          )}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4 rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-lg font-semibold">Submit a decision</h2>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-neutral-700">Reviewer name</label>
            <input
              className="mt-1 w-full rounded-md border border-neutral-300 px-3 py-2 text-sm"
              value={reviewerName}
              onChange={(e) => setReviewerName(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-neutral-700">Reviewer role</label>
            <select
              className="mt-1 w-full rounded-md border border-neutral-300 px-3 py-2 text-sm"
              value={reviewerRole}
              onChange={(e) => setReviewerRole(e.target.value)}
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-neutral-700">Action</label>
            <select
              className="mt-1 w-full rounded-md border border-neutral-300 px-3 py-2 text-sm"
              value={action}
              onChange={(e) => setAction(e.target.value)}
            >
              {ACTIONS.map((a) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-end gap-2">
            <input
              id="manager-approved"
              type="checkbox"
              checked={managerApproved}
              onChange={(e) => setManagerApproved(e.target.checked)}
            />
            <label htmlFor="manager-approved" className="text-sm text-neutral-700">
              Manager approval obtained (required to APPROVE a HIGH-priority claim as claims_officer)
            </label>
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-neutral-700">Justification (mandatory — Section 11.1)</label>
          <textarea
            className="mt-1 h-24 w-full rounded-md border border-neutral-300 p-3 text-sm"
            placeholder="e.g. Reviewed police abstract and repair invoices in person; vendor flag confirmed resolved as of 2025-07-01."
            value={justification}
            onChange={(e) => setJustification(e.target.value)}
          />
        </div>
        <button
          type="submit"
          className="rounded-md bg-brand px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          disabled={submitting}
        >
          {submitting ? "Submitting..." : "Submit override"}
        </button>
      </form>

      {submitError && (
        <div className="rounded-md bg-critical/10 px-4 py-3 text-sm text-critical ring-1 ring-critical/30">{submitError}</div>
      )}

      {entry && (
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
          <p className="text-sm text-good">
            Override recorded and hash-chained into the audit trail: <code className="font-mono">{entry.entry_hash}</code>
          </p>
          <pre className="max-h-64 overflow-auto rounded-md bg-neutral-100 p-3 text-xs">{JSON.stringify(entry, null, 2)}</pre>
          <Link to="/audit" className="inline-block font-medium text-brand hover:underline">
            View the audit trail →
          </Link>
        </div>
      )}
    </div>
  );
}
