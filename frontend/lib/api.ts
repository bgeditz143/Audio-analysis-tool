const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function token(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

function emitAuthChange() {
  window.dispatchEvent(new Event("authchange"));
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}/api/v1${path}`, {
    ...init,
    headers: {
      ...(init.body && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
      ...(token() ? { Authorization: `Bearer ${token()}` } : {}),
      ...(init.headers ?? {}),
    },
  });
  if (res.status === 401) {
    logout();
  }
  if (!res.ok) throw new Error((await res.text()) || res.statusText);
  return res.json() as Promise<T>;
}

export async function login(email: string, password: string) {
  const form = new URLSearchParams({ username: email, password });
  const res = await fetch(`${BASE}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form,
  });
  if (!res.ok) throw new Error("Invalid email or password");
  const data = await res.json();
  localStorage.setItem("token", data.access_token);
  try {
    const me = await api<{ full_name: string; role: string; email: string }>("/auth/me");
    localStorage.setItem("user", JSON.stringify(me));
  } catch {
    /* ignore */
  }
  emitAuthChange();
  return data;
}

export function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  emitAuthChange();
}

export async function uploadCall(file: File, doctorName?: string) {
  const fd = new FormData();
  fd.append("file", file);
  if (doctorName) fd.append("doctor_name", doctorName);
  return api<{ id: string; processing_status: string; call_status: string | null }>("/calls/upload", {
    method: "POST",
    body: fd,
  });
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const fetcher = (path: string) => api<any>(path);
