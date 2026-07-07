export default function ScoreBar({ label, value, weight }: { label: string; value: number; weight?: number }) {
  const barColor = value >= 90 ? "bg-good" : value >= 75 ? "bg-warning" : "bg-critical";
  return (
    <div>
      <div className="flex items-baseline justify-between text-sm">
        <span className="font-medium text-neutral-700">
          {label}
          {weight !== undefined && <span className="ml-1 text-xs text-neutral-400">({weight}%)</span>}
        </span>
        <span className="tabular-nums text-neutral-600">{value}</span>
      </div>
      <div className="mt-1 h-2 w-full rounded-full bg-neutral-200">
        <div
          className={`h-2 rounded-full ${barColor}`}
          style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
        />
      </div>
    </div>
  );
}
