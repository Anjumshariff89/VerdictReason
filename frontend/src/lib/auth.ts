import { z } from "zod";
import { getApiBaseUrl } from "@/lib/api";

const AUTH_STORAGE_KEY = "vr_auth_session_v1";

const PROTECTED_PREFIXES = [
  "/search",
  "/analysis",
  "/explorer",
  "/case",
  "/compare",
  "/resources",
  "/saved",
  "/reports",
  "/analyser",
  "/bns-bnss",
];

export function isSafeInternalPath(path: string | null | undefined): path is string {
  if (!path || typeof path !== "string") return false;
  const trimmed = path.trim();
  return (
    trimmed.startsWith("/") &&
    !trimmed.startsWith("//") &&
    !trimmed.includes("\\") &&
    !trimmed.toLowerCase().startsWith("/http:") &&
    !trimmed.toLowerCase().startsWith("/https:")
  );
}

export function isProtectedRoute(path: string | null | undefined): boolean {
  if (!isSafeInternalPath(path)) return false;
  const pathname =
    path.split("?")[0].split("#")[0].replace(/\.html$/i, "").replace(/\/$/, "") || "/";
  return PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

const StoredSessionSchema = z.object({
  access_token: z.string().min(1),
  expires_at: z.number().nullable().optional(),
  remember_me: z.boolean().optional(),
  user: z.object({
    id: z.string(),
    email: z.string().nullable().optional(),
  }),
});

export type AuthSession = z.infer<typeof StoredSessionSchema>;

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
    window.sessionStorage.removeItem(AUTH_STORAGE_KEY);
  } catch {
    // Ignore storage access errors
  }
}

export function saveAuthSession(session: AuthSession, rememberMe: boolean): void {
  if (typeof window === "undefined") return;
  clearAuthSession();
  const payload = JSON.stringify({ ...session, remember_me: rememberMe });
  try {
    if (rememberMe) {
      window.localStorage.setItem(AUTH_STORAGE_KEY, payload);
    } else {
      window.sessionStorage.setItem(AUTH_STORAGE_KEY, payload);
    }
  } catch {
    // Ignore quota/private-mode storage errors
  }
}

export function getStoredAuthSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw =
      window.localStorage.getItem(AUTH_STORAGE_KEY) ||
      window.sessionStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = StoredSessionSchema.safeParse(JSON.parse(raw));
    if (!parsed.success) {
      clearAuthSession();
      return null;
    }
    const { expires_at } = parsed.data;
    if (typeof expires_at === "number" && expires_at * 1000 <= Date.now()) {
      clearAuthSession();
      return null;
    }
    return parsed.data;
  } catch {
    clearAuthSession();
    return null;
  }
}

export async function loginWithEmail(
  email: string,
  password: string,
  rememberMe: boolean
): Promise<AuthSession> {
  const res = await fetch(`${getApiBaseUrl()}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, remember_me: rememberMe }),
  });

  const body = (await res.json().catch(() => ({}))) as {
    detail?: string;
    access_token?: string;
    expires_at?: number | null;
    user?: { id: string; email?: string | null };
  };

  if (!res.ok || !body.access_token || !body.user) {
    throw new Error(body.detail || `Sign-in failed (HTTP ${res.status}).`);
  }

  const session: AuthSession = {
    access_token: body.access_token,
    expires_at: body.expires_at ?? null,
    remember_me: rememberMe,
    user: body.user,
  };
  saveAuthSession(session, rememberMe);
  return session;
}

export async function verifySessionWithServer(
  accessToken: string
): Promise<{ id: string; email?: string | null }> {
  const res = await fetch(`${getApiBaseUrl()}/api/auth/me`, {
    method: "GET",
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  const body = (await res.json().catch(() => ({}))) as {
    detail?: string;
    user?: { id: string; email?: string | null };
  };
  if (!res.ok || !body.user) {
    clearAuthSession();
    throw new Error(body.detail || "Session expired.");
  }
  return body.user;
}

export async function logoutAuthSession(): Promise<void> {
  const existing = getStoredAuthSession();
  clearAuthSession();
  if (!existing?.access_token) return;
  try {
    await fetch(`${getApiBaseUrl()}/api/auth/logout`, {
      method: "POST",
      headers: { Authorization: `Bearer ${existing.access_token}` },
    });
  } catch {
    // Best-effort server sign-out
  }
}

export async function requestPasswordReset(email: string): Promise<string> {
  const redirectTo =
    typeof window !== "undefined" ? `${window.location.origin}/login` : undefined;
  const res = await fetch(`${getApiBaseUrl()}/api/auth/forgot-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, redirect_to: redirectTo }),
  });
  const body = (await res.json().catch(() => ({}))) as {
    detail?: string;
    message?: string;
  };
  if (!res.ok) {
    throw new Error(body.detail || `Password reset failed (HTTP ${res.status}).`);
  }
  return (
    body.message ||
    "If an account exists for that email, a password reset link has been sent."
  );
}

export interface RegisterResult {
  session: AuthSession | null;
  requiresConfirmation: boolean;
  message?: string;
}

export async function registerWithEmail(
  email: string,
  password: string,
  rememberMe: boolean
): Promise<RegisterResult> {
  const res = await fetch(`${getApiBaseUrl()}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, remember_me: rememberMe }),
  });

  const body = (await res.json().catch(() => ({}))) as {
    detail?: string;
    message?: string;
    requires_email_confirmation?: boolean;
    access_token?: string;
    expires_at?: number | null;
    user?: { id: string; email?: string | null };
  };

  if (!res.ok) {
    throw new Error(body.detail || `Registration failed (HTTP ${res.status}).`);
  }

  if (body.access_token && body.user) {
    const session: AuthSession = {
      access_token: body.access_token,
      expires_at: body.expires_at ?? null,
      remember_me: rememberMe,
      user: body.user,
    };
    saveAuthSession(session, rememberMe);
    return { session, requiresConfirmation: false };
  }

  return {
    session: null,
    requiresConfirmation: Boolean(body.requires_email_confirmation ?? true),
    message:
      body.message ||
      "Account created. Please check your email to confirm your address before signing in.",
  };
}
