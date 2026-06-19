"use client";
import { useRef, useState } from "react";
import useSWR from "swr";
import { useRouter } from "next/navigation";
import { fetcher, uploadCall, login } from "../lib/api";
import { useAuth } from "../lib/auth";
import { WaveMark } from "../components/Brand";
import { AudioLoader } from "../components/AudioLoader";
import { StatusBadge } from "../components/StatusBadge";

export default function Home() {
  const { authed } = useAuth();
  return authed ? <Dashboard /> : <LoginScreen />;
}

/* ---------------- Login ---------------- */
function LoginScreen() {
  const [email, setEmail] = useState("mr@brenin.co");
  const [pw, setPw] = useState("mr123");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  return (
    <div className="grid min-h-[78vh] place-items-center">
      <div className="w-full max-w-md animate-fade-up">
        <div className="glass overflow-hidden">
          <div className="relative px-8 pt-10 pb-8">
            <div className="pointer-events-none absolute inset-x-0 -top-px h-px bg-gradient-to-r from-transparent via-fuchsia-400/60 to-transparent" />
            <div className="flex flex-col items-center text-center">
              <div className="mb-4 grid place-items-center rounded-2xl border border-white/10 bg-white/[0.05] p-3 animate-floaty">
                <WaveMark className="h-9 w-9" />
              </div>
              <h1 className="text-2xl font-semibold tracking-tight">
                Welcome to Call<span className="gradient-text">IQ</span>
              </h1>
              <p className="mt-1.5 text-sm text-slate-400">
                Sign in to analyze your MR–Doctor calls
              </p>
            </div>

            <form
              className="mt-8 space-y-4"
              onSubmit={async (e) => {
                e.preventDefault();
                setErr("");
                setLoading(true);
                try {
                  await login(email, pw);
                } catch {
                  setErr("Invalid email or password");
                } finally {
                  setLoading(false);
                }
              }}
            >
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-400">Email</label>
                <input className="field" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-400">Password</label>
                <input className="field" type="password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder="••••••••" />
              </div>
              {err && (
                <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">
                  {err}
                </div>
              )}
              <button className="btn-primary w-full" disabled={loading}>
                {loading ? (
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                ) : (
                  "Sign in"
                )}
              </button>
            </form>
          </div>

          <div className="border-t border-white/10 bg-white/[0.02] px-8 py-3 text-center text-xs text-slate-500">
            Demo: <span className="text-slate-300">admin@brenin.co / admin123</span> ·{" "}
            <span className="text-slate-300">mr@brenin.co / mr123</span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ---------------- Dashboard ---------------- */
type Call = {
  id: string;
  filename: string;
  doctor_name: string | null;
  duration_seconds: number | null;
  processing_status: string;
  call_status: string | null;
  confidence: number | null;
  overall_score: number | null;
  created_at: string;
};

function Dashboard() {
  const { data: calls, mutate } = useSWR<Call[]>("/calls", fetcher, { refreshInterval: 5000 });
  const [file, setFile] = useState<File | null>(null);
  const [doctor, setDoctor] = useState("");
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  const completed = calls?.filter((c) => c.processing_status === "COMPLETED") ?? [];
  const avg =
    completed.length > 0
      ? Math.round(completed.reduce((a, c) => a + (c.overall_score ?? 0), 0) / completed.length)
      : null;

  async function doUpload() {
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadCall(file, doctor || undefined);
      setFile(null);
      setDoctor("");
      await mutate();
      router.push(`/calls/${res.id}`);
    } catch (e) {
      alert("Upload failed: " + (e as Error).message);
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-8">
      {uploading && <AudioLoader overlay />}

      {/* Hero */}
      <div className="animate-fade-up">
        <h1 className="text-3xl font-semibold tracking-tight">Call Dashboard</h1>
        <p className="mt-1 text-slate-400">Upload a recording to get an instant AI analysis.</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Stat label="Total calls" value={calls?.length ?? "—"} />
        <Stat label="Analyzed" value={completed.length} />
        <Stat label="Avg score" value={avg ?? "—"} accent />
        <Stat label="Processing" value={calls?.filter((c) => c.processing_status === "PROCESSING").length ?? 0} />
      </div>

      {/* Upload */}
      <div className="glass p-6 animate-fade-up">
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            if (e.dataTransfer.files?.[0]) setFile(e.dataTransfer.files[0]);
          }}
          onClick={() => inputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition ${
            dragOver ? "border-fuchsia-400/70 bg-fuchsia-500/5" : "border-white/15 hover:border-white/30"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".mp3,.wav,.m4a,.aac,.ogg,.mpeg,.mpga,.flac,.webm,audio/*"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          <WaveMark className="mx-auto mb-3 h-8 w-8 opacity-80" />
          {file ? (
            <p className="font-medium text-white">{file.name}</p>
          ) : (
            <>
              <p className="font-medium text-slate-200">Drop an audio file or click to browse</p>
              <p className="mt-1 text-xs text-slate-500">MP3, WAV, M4A, AAC, OGG, MPEG, FLAC, WEBM · min 20s</p>
            </>
          )}
        </div>

        <div className="mt-4 flex flex-col gap-3 sm:flex-row">
          <input
            className="field sm:max-w-xs"
            placeholder="Doctor name (optional)"
            value={doctor}
            onChange={(e) => setDoctor(e.target.value)}
          />
          <button className="btn-primary sm:ml-auto" disabled={!file || uploading} onClick={doUpload}>
            <WaveMark className="h-4 w-4" />
            Analyze call
          </button>
        </div>
      </div>

      {/* Calls list */}
      <div className="animate-fade-up">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
          Recent calls
        </h2>
        {!calls ? (
          <div className="space-y-2">
            {[0, 1, 2].map((i) => (
              <div key={i} className="skeleton h-16 rounded-xl" />
            ))}
          </div>
        ) : calls.length === 0 ? (
          <div className="glass grid place-items-center py-16 text-center text-slate-500">
            No calls yet — upload your first recording above.
          </div>
        ) : (
          <div className="space-y-2.5">
            {calls.map((c) => (
              <CallRow key={c.id} call={c} onOpen={() => router.push(`/calls/${c.id}`)} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function Stat({ label, value, accent }: { label: string; value: any; accent?: boolean }) {
  return (
    <div className="glass px-4 py-4">
      <div className="text-xs uppercase tracking-wider text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-semibold ${accent ? "gradient-text" : "text-white"}`}>
        {value}
      </div>
    </div>
  );
}

function CallRow({ call, onOpen }: { call: Call; onOpen: () => void }) {
  const processing = call.processing_status === "PROCESSING";
  const failed = call.processing_status === "FAILED";
  return (
    <button
      onClick={onOpen}
      className="glass flex w-full items-center gap-4 px-4 py-3.5 text-left transition hover:border-white/20 hover:bg-white/[0.06]"
    >
      <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-white/[0.05] border border-white/10">
        {processing ? (
          <span className="flex items-end gap-0.5 h-4">
            {[0, 1, 2].map((b) => (
              <span key={b} className="w-1 h-full origin-bottom rounded bg-fuchsia-400 animate-wave" style={{ animationDelay: `${b * 0.15}s` }} />
            ))}
          </span>
        ) : (
          <svg viewBox="0 0 24 24" className="h-5 w-5 text-slate-400" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M9 18V5l12-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm12-2a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        )}
      </div>

      <div className="min-w-0 flex-1">
        <div className="truncate font-medium text-slate-100">{call.filename}</div>
        <div className="text-xs text-slate-500">
          {call.doctor_name ? `${call.doctor_name} · ` : ""}
          {call.duration_seconds ? `${Math.round(call.duration_seconds)}s · ` : ""}
          {new Date(call.created_at).toLocaleString()}
        </div>
      </div>

      {failed ? (
        <StatusBadge status="FAILED" />
      ) : processing ? (
        <span className="chip bg-amber-500/15 text-amber-300">Processing…</span>
      ) : (
        <div className="flex items-center gap-3">
          {call.overall_score != null && (
            <div className="text-right">
              <div className="text-lg font-semibold text-white">{call.overall_score}</div>
              <div className="text-[10px] uppercase tracking-wider text-slate-500">score</div>
            </div>
          )}
          <StatusBadge status={call.call_status} />
        </div>
      )}
    </button>
  );
}
