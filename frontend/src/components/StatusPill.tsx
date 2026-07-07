const TONE_CLASSES: Record<string, string> = {
  PASS: "bg-good/10 text-good ring-1 ring-good/30",
  APPROVE: "bg-good/10 text-good ring-1 ring-good/30",
  NOT_REQUIRED: "bg-good/10 text-good ring-1 ring-good/30",
  FAIL: "bg-critical/10 text-critical ring-1 ring-critical/30",
  DENY: "bg-critical/10 text-critical ring-1 ring-critical/30",
  REQUIRED: "bg-warning/10 text-amber-700 ring-1 ring-warning/40",
  REVIEW: "bg-warning/10 text-amber-700 ring-1 ring-warning/40",
  INVESTIGATE: "bg-warning/10 text-amber-700 ring-1 ring-warning/40",
  ESCALATE: "bg-serious/10 text-serious ring-1 ring-serious/30",
  HIGH: "bg-critical/10 text-critical ring-1 ring-critical/30",
  MEDIUM: "bg-warning/10 text-amber-700 ring-1 ring-warning/40",
  LOW: "bg-good/10 text-good ring-1 ring-good/30",
};

export default function StatusPill({ label }: { label: string }) {
  const tone = TONE_CLASSES[label] ?? "bg-neutral-100 text-neutral-700 ring-1 ring-neutral-300";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${tone}`}>
      {label.replace(/_/g, " ")}
    </span>
  );
}
