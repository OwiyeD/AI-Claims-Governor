import { useEffect, useState } from "react";
import { getAudit, listClaims, verifyAudit } from "../api/client";
import type { AuditEntry, AuditVerification, ClaimSummary } from "../api/types";

export default function AuditTrail() {
  const [claims, setClaims] = useState<ClaimSummary[]>([]);
  const [claimFilter, setClaimFilter] = useState<string>("");
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [verification, setVerification] = useState<AuditVerification | null>(null);
  const [selectedIdx, setSelectedIdx] = useState<number>(-1);

  useEffect(() => {
    listClaims().then(setClaims);
  }, []);

  useEffect(() => {
    const filter = claimFilter || undefined;
    Promise.all([getAudit(filter), verifyAudit(filter)]).then(([e, v]) => {
      setEntries(e);
      setVerification(v);
      setSelectedIdx(e.length - 1);
    });
  }, [claimFilter]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">🧾 Immutable Audit Trail</h1>
        <p className="text-sm text-neutral-500">
          Doc Section 15/16.2 — every decision and override is hash-chained (SHA-256) so tampering is detectable.
        </p>
      </div>

      <select
        className="w-full max-w-md rounded-md border border-neutral-300 px-3 py-2 text-sm"
        value={claimFilter}
        onChange={(e) => setClaimFilter(e.target.value)}
      >
        <option value="">(all claims)</option>
        {claims.map((c) => (
          <option key={c.claim_id} value={c.claim_id}>
            {c.claim_id}
          </option>
        ))}
      </select>

      {verification && (
        <div
          className={`rounded-md px-4 py-3 text-sm ring-1 ${
            verification.chain_intact
              ? "bg-good/10 text-good ring-good/30"
              : "bg-critical/10 text-critical ring-critical/30"
          }`}
        >
          {verification.chain_intact
            ? `Hash chain verified intact across ${verification.entries_checked} entries.`
            : "Hash chain verification FAILED — the audit trail may have been tampered with."}
        </div>
      )}

      {entries.length === 0 ? (
        <p className="text-neutral-500">No audit entries yet. Process a claim on the Submit Claim page first.</p>
      ) : (
        <>
          <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white p-6">
            <table className="w-full min-w-max text-sm">
              <thead>
                <tr className="text-left text-neutral-500">
                  <th className="pb-2 pr-4 font-medium">Time</th>
                  <th className="pb-2 pr-4 font-medium">Claim</th>
                  <th className="pb-2 pr-4 font-medium">Event</th>
                  <th className="pb-2 pr-4 font-medium">Actor</th>
                  <th className="pb-2 pr-4 font-medium">Entry Hash</th>
                  <th className="pb-2 font-medium">Prev Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {entries.map((e, i) => (
                  <tr
                    key={i}
                    className={`cursor-pointer ${i === selectedIdx ? "bg-brand/5" : "hover:bg-neutral-50"}`}
                    onClick={() => setSelectedIdx(i)}
                  >
                    <td className="py-2 pr-4 text-neutral-500">{e.created_at}</td>
                    <td className="py-2 pr-4">{e.claim_id}</td>
                    <td className="py-2 pr-4">{e.event_type}</td>
                    <td className="py-2 pr-4">{e.actor}</td>
                    <td className="py-2 pr-4 font-mono text-xs">{e.entry_hash.slice(0, 22)}...</td>
                    <td className="py-2 font-mono text-xs text-neutral-500">
                      {e.prev_hash ? `${e.prev_hash.slice(0, 22)}...` : "(genesis)"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {selectedIdx >= 0 && (
            <div className="rounded-lg border border-neutral-200 bg-white p-6">
              <h2 className="mb-3 text-lg font-semibold">
                Entry detail — #{selectedIdx + 1} {entries[selectedIdx].event_type}
              </h2>
              <pre className="max-h-96 overflow-auto rounded-md bg-neutral-100 p-3 text-xs">
                {JSON.stringify(entries[selectedIdx], null, 2)}
              </pre>
            </div>
          )}
        </>
      )}
    </div>
  );
}
