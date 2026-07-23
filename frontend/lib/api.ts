import type { Workspace } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export type Session = { token: string; user: { id: string; email: string; full_name: string }; workspace?: Workspace };

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("hdp-session");
  if (!raw) return null;
  try { return JSON.parse(raw) as Session; } catch { return null; }
}

export function saveSession(session: Session): void {
  localStorage.setItem("hdp-session", JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem("hdp-session");
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = getSession();
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (session?.token) headers.set("Authorization", `Bearer ${session.token}`);
  if (session?.workspace?.id) headers.set("X-Workspace-ID", session.workspace.id);
  const response = await fetch(`${API_URL}${path}`, { ...init, headers, cache: "no-store" });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail));
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export async function login(email: string, password: string): Promise<Session> {
  const result = await api<{ access_token: string; user: Session["user"] }>("/auth/login", {
    method: "POST", body: JSON.stringify({ email, password })
  });
  const partial = { token: result.access_token, user: result.user };
  saveSession(partial);
  const workspaces = await api<Workspace[]>("/workspaces");
  const session = { ...partial, workspace: workspaces[0] };
  saveSession(session);
  return session;
}
