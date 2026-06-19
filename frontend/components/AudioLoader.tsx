"use client";
import { useEffect, useState } from "react";

const DEFAULT_STEPS = [
  "Uploading audio…",
  "Transcribing speech…",
  "Identifying speakers…",
  "Analyzing the conversation…",
  "Detecting objections & compliance…",
  "Scoring the call…",
];

/** Animated audio-analysis loader: an equalizer waveform + cycling status text. */
export function AudioLoader({
  steps = DEFAULT_STEPS,
  overlay = false,
}: {
  steps?: string[];
  overlay?: boolean;
}) {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((v) => (v + 1) % steps.length), 1900);
    return () => clearInterval(t);
  }, [steps.length]);

  const bars = [0, 1, 2, 3, 4, 5, 6, 7, 8];

  const inner = (
    <div className="flex flex-col items-center gap-6 text-center">
      <div className="relative grid place-items-center">
        <span className="absolute h-24 w-24 rounded-full border border-indigo-400/40 animate-pulse-ring" />
        <span className="absolute h-24 w-24 rounded-full border border-fuchsia-400/30 animate-pulse-ring [animation-delay:1s]" />
        <div className="flex items-end gap-1.5 h-16">
          {bars.map((b) => (
            <span
              key={b}
              className="w-2 h-full origin-bottom rounded-full bg-gradient-to-t from-indigo-500 via-fuchsia-500 to-cyan-300 animate-wave"
              style={{ animationDelay: `${b * 0.1}s` }}
            />
          ))}
        </div>
      </div>
      <div>
        <p className="text-base font-medium text-white">{steps[i]}</p>
        <p className="mt-1 text-sm text-slate-500">This runs the full AI analysis pipeline.</p>
      </div>
      <div className="flex gap-1.5">
        {steps.map((_, idx) => (
          <span
            key={idx}
            className={`h-1.5 rounded-full transition-all duration-500 ${
              idx === i ? "w-6 bg-fuchsia-400" : "w-1.5 bg-white/15"
            }`}
          />
        ))}
      </div>
    </div>
  );

  if (!overlay) return inner;

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-ink-900/80 backdrop-blur-md animate-fade-up">
      <div className="glass px-10 py-12 shadow-glow">{inner}</div>
    </div>
  );
}
