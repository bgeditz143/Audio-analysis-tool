"use client";
import useSWR from "swr";
import Link from "next/link";
import { fetcher } from "../../../lib/api";
import { AudioLoader } from "../../../components/AudioLoader";
import { StatusBadge } from "../../../components/StatusBadge";

type Report = {
  call_id: string;
  call_status: string | null;
  confidence: number | null;
  overall_score: number | null;
  executive_summary: string | null;
  doctor_sentiment: { label: string; score: number; reasoning: string } | null;
  topics: { name: string; type: string; relevance: number }[];
  objections: { category: string; severity: string; quote: string; timestamp: string | null; handling: string | null }[];
  coverage_score: number | null;
  coverage: { section: string; covered: boolean; score: number; evidence: string | null }[];
  compliance_alerts: { type: string; severity: string; quote: string; explanation: string | null }[];
  quality: Record<string, number | null>;
  recommendations: string[];
  next_action: string | null;
};

export default function ReportPage({ params }: { params: { id: string } }) {
  const { data: r, error } = useSWR<Report>(`/calls/${params.id}/report`, fetcher, {
    refreshInterval: (d) => (d ? 0 : 4000),
    shouldRetryOnError: false,
  });

  return (
    <div className="space-y-6">
      <BackBar />
      {error ? (
        <div className="glass grid place-items-center gap-3 py-20 text-center">
          <AudioLoader />
          <p className="mt-4 text-sm text-slate-400">Analysis is still processing — this page will update automatically.</p>
        </div>
      ) : !r ? (
        <div className="glass grid place-items-center py-20">
          <AudioLoader />
        </div>
      ) : (
        <ReportBody r={r} />
      )}
    </div>
  );
}

function BackBar() {
  return (
    <Link href="/" className="btn-ghost w-fit text-sm">
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M19 12H5M12 19l-7-7 7-7" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      Back to dashboard
    </Link>
  );
}

function ReportBody({ r }: { r: Report }) {
  return (
    <div className="space-y-6 animate-fade-up">
      {/* Overview header */}
      <div className="glass flex flex-col items-center gap-6 p-6 sm:flex-row sm:items-center">
        <ScoreRing score={r.overall_score ?? 0} />
        <div className="flex-1 text-center sm:text-left">
          <div className="flex flex-wrap items-center justify-center gap-3 sm:justify-start">
            <StatusBadge status={r.call_status} />
            <span className="text-sm text-slate-400">
              Confidence <span className="font-semibold text-slate-200">{r.confidence}%</span>
            </span>
          </div>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-300">{r.executive_summary}</p>
          {r.next_action && (
            <div className="mt-3 rounded-xl border border-indigo-400/20 bg-indigo-500/10 px-4 py-2.5 text-sm text-indigo-200">
              <span className="font-medium">Next action:</span> {r.next_action}
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Sentiment */}
        <Card title="Doctor Sentiment" icon="sentiment">
          {r.doctor_sentiment && (
            <div>
              <div className="flex items-center gap-3">
                <span className={`chip ring-1 ${sentimentTone(r.doctor_sentiment.label)}`}>
                  {r.doctor_sentiment.label}
                </span>
                <span className="text-2xl font-semibold text-white">{r.doctor_sentiment.score}<span className="text-sm text-slate-500">/100</span></span>
              </div>
              <p className="mt-3 text-sm text-slate-400">{r.doctor_sentiment.reasoning}</p>
            </div>
          )}
        </Card>

        {/* Quality scorecard */}
        <Card title="Quality Scorecard" icon="quality">
          <div className="space-y-3">
            {Object.entries(r.quality).map(([k, v]) => (
              <Meter key={k} label={k.replace(/_/g, " ")} value={v ?? 0} />
            ))}
          </div>
        </Card>

        {/* Coverage matrix */}
        <Card title={`Product Coverage · ${r.coverage_score}/100`} icon="coverage">
          <div className="space-y-1.5">
            {r.coverage.map((c) => (
              <div key={c.section} className="flex items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-white/[0.03]">
                <span className={`grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] ${c.covered ? "bg-emerald-500/20 text-emerald-300" : "bg-white/10 text-slate-500"}`}>
                  {c.covered ? "✓" : "–"}
                </span>
                <span className="flex-1 text-sm text-slate-300">{c.section}</span>
                <span className="text-sm font-medium text-slate-400">{c.score}</span>
              </div>
            ))}
          </div>
        </Card>

        {/* Topics */}
        <Card title="Topics Discussed" icon="topics">
          <div className="flex flex-wrap gap-2">
            {r.topics.length === 0 && <p className="text-sm text-slate-500">None detected.</p>}
            {r.topics.map((t, i) => (
              <span key={i} className="chip bg-white/[0.06] text-slate-200 ring-1 ring-white/10">
                {t.name}
                <span className="text-slate-500">· {Math.round(t.relevance * 100)}%</span>
              </span>
            ))}
          </div>
        </Card>

        {/* Objections */}
        <Card title="Objections" icon="objections">
          {r.objections.length === 0 ? (
            <p className="text-sm text-slate-500">No objections detected.</p>
          ) : (
            <div className="space-y-3">
              {r.objections.map((o, i) => (
                <div key={i} className="rounded-xl border border-white/10 bg-white/[0.02] p-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-slate-100">{o.category}</span>
                    <span className={`chip ring-1 ${severityTone(o.severity)}`}>{o.severity}</span>
                    {o.timestamp && <span className="ml-auto text-xs text-slate-500">{o.timestamp}</span>}
                  </div>
                  <p className="mt-2 text-sm italic text-slate-400">“{o.quote}”</p>
                  {o.handling && <p className="mt-1.5 text-sm text-indigo-200">→ {o.handling}</p>}
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Compliance */}
        <Card title="Compliance Alerts" icon="compliance">
          {r.compliance_alerts.length === 0 ? (
            <div className="flex items-center gap-2 text-sm text-emerald-300">
              <span className="grid h-5 w-5 place-items-center rounded-full bg-emerald-500/20">✓</span>
              No compliance issues flagged.
            </div>
          ) : (
            <div className="space-y-3">
              {r.compliance_alerts.map((c, i) => (
                <div key={i} className="rounded-xl border border-red-500/20 bg-red-500/5 p-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-red-200">{c.type}</span>
                    <span className={`chip ring-1 ${severityTone(c.severity)}`}>{c.severity}</span>
                  </div>
                  <p className="mt-2 text-sm italic text-slate-400">“{c.quote}”</p>
                  {c.explanation && <p className="mt-1.5 text-sm text-slate-400">{c.explanation}</p>}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Recommendations */}
      <Card title="Coaching Recommendations" icon="coaching">
        <ul className="space-y-2.5">
          {r.recommendations.map((rec, i) => (
            <li key={i} className="flex gap-3 text-sm text-slate-300">
              <span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-[11px] font-semibold text-white">
                {i + 1}
              </span>
              {rec}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

/* ---------------- bits ---------------- */
function Card({ title, children }: { title: string; icon?: string; children: React.ReactNode }) {
  return (
    <div className="glass p-5">
      <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-400">{title}</h3>
      {children}
    </div>
  );
}

function Meter({ label, value }: { label: string; value: number }) {
  const color = value >= 75 ? "from-emerald-400 to-cyan-400" : value >= 50 ? "from-indigo-400 to-fuchsia-400" : "from-amber-400 to-red-400";
  return (
    <div>
      <div className="mb-1 flex justify-between text-sm">
        <span className="capitalize text-slate-300">{label}</span>
        <span className="font-medium text-slate-200">{value}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/10">
        <div className={`h-full rounded-full bg-gradient-to-r ${color} transition-all duration-700`} style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

function ScoreRing({ score }: { score: number }) {
  const R = 46;
  const C = 2 * Math.PI * R;
  const offset = C - (score / 100) * C;
  const stroke = score >= 70 ? "#34d399" : score >= 50 ? "#a78bfa" : "#f87171";
  return (
    <div className="relative grid h-32 w-32 shrink-0 place-items-center">
      <svg className="h-32 w-32 -rotate-90" viewBox="0 0 110 110">
        <circle cx="55" cy="55" r={R} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="9" />
        <circle
          cx="55" cy="55" r={R} fill="none" stroke={stroke} strokeWidth="9" strokeLinecap="round"
          strokeDasharray={C} strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 1s ease" }}
        />
      </svg>
      <div className="absolute text-center">
        <div className="text-3xl font-bold text-white">{score}</div>
        <div className="text-[10px] uppercase tracking-wider text-slate-500">Overall</div>
      </div>
    </div>
  );
}

function sentimentTone(s: string) {
  return s === "POSITIVE"
    ? "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30"
    : s === "NEGATIVE"
    ? "bg-red-500/15 text-red-300 ring-red-500/30"
    : "bg-slate-500/15 text-slate-300 ring-slate-500/30";
}

function severityTone(s: string) {
  const m: Record<string, string> = {
    LOW: "bg-slate-500/15 text-slate-300 ring-slate-500/30",
    MEDIUM: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
    HIGH: "bg-orange-500/15 text-orange-300 ring-orange-500/30",
    CRITICAL: "bg-red-500/15 text-red-300 ring-red-500/30",
  };
  return m[s] ?? "bg-white/10 text-slate-300 ring-white/10";
}
