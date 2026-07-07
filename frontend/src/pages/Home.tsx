import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { checkHealth } from "../api/client";

export default function Home() {
  const [healthy, setHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    checkHealth().then(setHealthy);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold text-neutral-900">🛡️ ClaimGov AI</h1>
        <p className="mt-1 text-neutral-500">
          An Enterprise AI Governance Agent for Insurance Claims Decisioning — Byte Force, Hackathon Track 03 / 01
        </p>
      </div>

      {healthy === null ? null : healthy ? (
        <div className="rounded-md bg-good/10 px-4 py-3 text-sm text-good ring-1 ring-good/30">
          Backend connected (FastAPI orchestration engine is running).
        </div>
      ) : (
        <div className="rounded-md bg-critical/10 px-4 py-3 text-sm text-critical ring-1 ring-critical/30">
          Backend not reachable. Start it with: <code className="font-mono">uvicorn backend.main:app --reload</code>
        </div>
      )}

      <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-xl font-semibold">The problem</h2>
        <p className="text-neutral-700">
          Old Mutual East Africa's 2025 results show <strong>KSh 106.4 million</strong> in confirmed fraud losses —{" "}
          <strong>42% from internal staff</strong> — even after deploying e-KYC, AML screening, deduplication, and
          37 fraud controls. Fraud averted by AI fell from <strong>KSh 253M (2024) to KSh 193.6M (2025)</strong>.
          When fraud models, e-KYC, AML, and deduplication all run as separate systems, no one gets a single,
          explainable, auditable decision — even when every individual system is doing its job.
        </p>
      </section>

      <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-xl font-semibold">What ClaimGov AI does</h2>
        <p className="text-neutral-700">
          It doesn't replace an insurer's existing fraud/e-KYC/AML/deduplication systems — it sits on top of them,
          fuses their outputs into one <strong>evidence graph</strong>, and turns that into a single{" "}
          <strong>governed, explainable, auditable decision</strong>: a Governance Score, a policy-compliance check,
          a bias check, an immutable audit trail, and — where warranted — a mandatory human-review gate.
        </p>
      </section>

      <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="text-xl font-semibold">Walk through the demo</h2>
        <ol className="list-decimal space-y-2 pl-5 text-neutral-700">
          <li>
            <Link to="/submit" className="font-medium text-brand hover:underline">
              Submit Claim
            </Link>{" "}
            — pick a mock claim (or paste a custom payload) and run it through the six-agent pipeline.
          </li>
          <li>
            <span className="font-medium">Decision Card</span> — the governed decision: Decision Confidence vs. bare
            Fraud Score, full Governance Scorecard.
          </li>
          <li>
            <span className="font-medium">Human Review</span> — approve, deny, or escalate with a mandatory
            justification (segregation-of-duties enforced).
          </li>
          <li>
            <Link to="/audit" className="font-medium text-brand hover:underline">
              Audit Trail
            </Link>{" "}
            — the immutable, hash-chained record of every agent action and human override.
          </li>
          <li>
            <Link to="/dashboard" className="font-medium text-brand hover:underline">
              Governance Dashboard
            </Link>{" "}
            — portfolio-level view: volumes, average Governance Score, bias monitor, action mix.
          </li>
        </ol>
      </section>

      <p className="text-sm text-neutral-400">
        All AI services (e-KYC, AML, fraud scoring, OCR, LLM explanations) are fully simulated for this prototype —
        no live AWS calls, no external data.
      </p>
    </div>
  );
}
