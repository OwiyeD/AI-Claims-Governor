import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, getSamples, processRaw, processSample } from "../api/client";
import { useLastClaim } from "../context/LastClaimContext";
import type { ClaimIntake } from "../api/types";

const DESCRIPTIONS: Record<string, string> = {
  "OM-2025-001942":
    "Golden-path example from the doc — dedup FAIL + vendor FLAGGED + fraud HIGH -> Governance Score 96, human review required.",
  "OM-2025-002011": "Clean claim — everything passes -> auto-approved.",
  "OM-2025-002105": "Borderline e-KYC confidence, medium fraud score -> review band.",
  "OM-2025-002233": "Lapsed policy -> deterministic policy engine hard-denies regardless of fraud score.",
  "OM-2025-002390": "Otherwise clean, but trips the bias monitor -> Bias Checks component fails, human review required for fairness.",
};

const DEFAULT_CUSTOM_PAYLOAD: ClaimIntake = {
  claim_id: "OM-2025-CUSTOM",
  claimant: { ekyc_status: "PASS", ekyc_confidence: 0.95, otp_verified: true },
  policy: { status: "ACTIVE", premium_paid: true, coverage_limit: 1000000 },
  aml_screening: { status: "PASS", confidence: 0.97 },
  deduplication: { status: "PASS", similar_claims_count: 0, confidence: 0.95 },
  fraud_model: { score: 40, risk_level: "MEDIUM", confidence: 0.85 },
  vendor_database: { garage_status: "CLEAR", garage_flag_reason: null },
};

export default function SubmitClaim() {
  const [tab, setTab] = useState<"mock" | "custom">("mock");
  const [samples, setSamples] = useState<string[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [customText, setCustomText] = useState(JSON.stringify(DEFAULT_CUSTOM_PAYLOAD, null, 2));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<unknown>(null);

  const navigate = useNavigate();
  const { setLastClaimId } = useLastClaim();

  useEffect(() => {
    getSamples().then((r) => {
      setSamples(r.sample_claim_ids);
      setSelected(r.sample_claim_ids[0] ?? "");
    });
  }, []);

  async function runMock() {
    setLoading(true);
    setError(null);
    try {
      const res = await processSample(selected);
      setResult(res);
      setLastClaimId(selected);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function runCustom() {
    setLoading(true);
    setError(null);
    try {
      const payload = JSON.parse(customText) as ClaimIntake;
      const res = await processRaw(payload);
      setResult(res);
      setLastClaimId(payload.claim_id);
    } catch (e) {
      if (e instanceof SyntaxError) setError(`Invalid JSON: ${e.message}`);
      else setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">📥 Submit Claim</h1>
        <p className="text-sm text-neutral-500">
          Intake Agent -&gt; Evidence Agent -&gt; Policy Agent -&gt; Risk Agent -&gt; Governance Agent (doc Section
          7.2)
        </p>
      </div>

      <div className="flex gap-2 border-b border-neutral-200">
        <button
          className={`px-3 py-2 text-sm font-medium ${tab === "mock" ? "border-b-2 border-brand text-brand" : "text-neutral-500"}`}
          onClick={() => setTab("mock")}
        >
          Use a mock claim
        </button>
        <button
          className={`px-3 py-2 text-sm font-medium ${tab === "custom" ? "border-b-2 border-brand text-brand" : "text-neutral-500"}`}
          onClick={() => setTab("custom")}
        >
          Paste a custom payload
        </button>
      </div>

      {tab === "mock" && (
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
          <label className="block text-sm font-medium text-neutral-700">Mock claim</label>
          <select
            className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm"
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            {samples.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <p className="text-sm text-neutral-500">{DESCRIPTIONS[selected]}</p>
          <button
            className="rounded-md bg-brand px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            onClick={runMock}
            disabled={loading || !selected}
          >
            {loading ? "Running pipeline..." : "Run pipeline on this claim"}
          </button>
        </div>
      )}

      {tab === "custom" && (
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
          <label className="block text-sm font-medium text-neutral-700">Claim JSON</label>
          <textarea
            className="h-80 w-full rounded-md border border-neutral-300 p-3 font-mono text-xs"
            value={customText}
            onChange={(e) => setCustomText(e.target.value)}
          />
          <button
            className="rounded-md bg-brand px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            onClick={runCustom}
            disabled={loading}
          >
            {loading ? "Running pipeline..." : "Run pipeline on this payload"}
          </button>
        </div>
      )}

      {error && (
        <div className="rounded-md bg-critical/10 px-4 py-3 text-sm text-critical ring-1 ring-critical/30">
          {error}
        </div>
      )}

      {result != null && (
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
          <p className="text-sm text-good">
            Claim processed. Governance Score:{" "}
            {(result as { governance_score: { overall: number } }).governance_score.overall}
          </p>
          <button
            className="rounded-md bg-neutral-900 px-4 py-2 text-sm font-medium text-white"
            onClick={() => navigate(`/claims/${(result as { claim_id: string }).claim_id}`)}
          >
            View the governed decision card →
          </button>
          <pre className="max-h-96 overflow-auto rounded-md bg-neutral-100 p-3 text-xs">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
