"use client";
import { useEffect, useState } from "react";

export type User = { full_name: string; role: string; email: string };

export function useAuth() {
  const [state, setState] = useState<{ authed: boolean; user: User | null }>({
    authed: false,
    user: null,
  });

  useEffect(() => {
    const read = () => {
      const t = localStorage.getItem("token");
      let user: User | null = null;
      try {
        user = JSON.parse(localStorage.getItem("user") || "null");
      } catch {
        user = null;
      }
      setState({ authed: !!t, user });
    };
    read();
    window.addEventListener("authchange", read);
    window.addEventListener("storage", read);
    return () => {
      window.removeEventListener("authchange", read);
      window.removeEventListener("storage", read);
    };
  }, []);

  return state;
}
