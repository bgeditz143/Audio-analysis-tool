"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Brand } from "./Brand";
import { useAuth } from "../lib/auth";
import { logout } from "../lib/api";

export function Header() {
  const { authed, user } = useAuth();
  const router = useRouter();

  const initials = (user?.full_name || "?")
    .split(" ")
    .map((s) => s[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-ink-900/70 backdrop-blur-xl">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3">
        <Link href="/" className="transition hover:opacity-90">
          <Brand size="sm" />
        </Link>

        {authed && (
          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2.5 sm:flex">
              <div className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-xs font-semibold text-white">
                {initials}
              </div>
              <div className="leading-tight">
                <div className="text-sm font-medium text-slate-100">{user?.full_name}</div>
                <div className="text-[11px] uppercase tracking-wider text-slate-500">
                  {user?.role}
                </div>
              </div>
            </div>
            <button
              className="btn-ghost text-sm"
              onClick={() => {
                logout();
                router.push("/");
              }}
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M15 17l5-5-5-5M20 12H9M9 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h3" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Logout
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
