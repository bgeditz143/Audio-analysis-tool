export function StatusBadge({ status }: { status: string | null }) {
  const map: Record<string, string> = {
    VALID: "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30",
    PARTIALLY_VALID: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
    INVALID: "bg-red-500/15 text-red-300 ring-red-500/30",
    FAILED: "bg-red-500/15 text-red-300 ring-red-500/30",
  };
  const label = (status ?? "—").replace("_", " ");
  return (
    <span className={`chip ring-1 ${map[status ?? ""] ?? "bg-white/10 text-slate-300 ring-white/10"}`}>
      {label}
    </span>
  );
}
