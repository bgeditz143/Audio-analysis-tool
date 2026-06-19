export function WaveMark({ className = "h-6 w-6" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden>
      <defs>
        <linearGradient id="wm" x1="0" y1="0" x2="24" y2="24" gradientUnits="userSpaceOnUse">
          <stop stopColor="#818cf8" />
          <stop offset="0.5" stopColor="#e879f9" />
          <stop offset="1" stopColor="#67e8f9" />
        </linearGradient>
      </defs>
      {[
        { x: 2, h: 6 },
        { x: 6.5, h: 12 },
        { x: 11, h: 18 },
        { x: 15.5, h: 10 },
        { x: 20, h: 5 },
      ].map((b, i) => (
        <rect
          key={i}
          x={b.x}
          y={(24 - b.h) / 2}
          width="2.4"
          height={b.h}
          rx="1.2"
          fill="url(#wm)"
        />
      ))}
    </svg>
  );
}

export function Brand({ size = "md" }: { size?: "sm" | "md" }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="grid place-items-center rounded-xl bg-white/[0.06] border border-white/10 p-1.5">
        <WaveMark className={size === "sm" ? "h-5 w-5" : "h-6 w-6"} />
      </div>
      <div className="leading-tight">
        <div className={`font-semibold tracking-tight ${size === "sm" ? "text-base" : "text-lg"}`}>
          Call<span className="gradient-text">IQ</span>
        </div>
        <div className="text-[10px] uppercase tracking-[0.18em] text-slate-500">
          Conversation Intelligence
        </div>
      </div>
    </div>
  );
}
