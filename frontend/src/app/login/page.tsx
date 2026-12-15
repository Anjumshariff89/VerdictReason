"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import {
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Lock,
  LogOut,
  Mail,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  getStoredAuthSession,
  loginWithEmail,
  logoutAuthSession,
  requestPasswordReset,
  verifySessionWithServer,
  type AuthSession,
} from "@/lib/auth";

const loginSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
  password: z
    .string()
    .min(6, "Password must be at least 6 characters."),
  rememberMe: z.boolean(),
});

const resetSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
});

type LoginFormValues = z.infer<typeof loginSchema>;
type ResetFormValues = z.infer<typeof resetSchema>;

export default function LoginPage() {
  const router = useRouter();
  const [showPassword, setShowPassword] = useState(false);
  const [mode, setMode] = useState<"login" | "forgot">("login");
  const [serverError, setServerError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [activeSession, setActiveSession] = useState<AuthSession | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  const loginForm = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "", rememberMe: false },
  });

  const resetForm = useForm<ResetFormValues>({
    resolver: zodResolver(resetSchema),
    defaultValues: { email: "" },
  });

  useEffect(() => {
    let mounted = true;
    const stored = getStoredAuthSession();
    if (!stored) {
      setCheckingSession(false);
      return;
    }
    verifySessionWithServer(stored.access_token)
      .then((user) => {
        if (mounted) {
          setActiveSession({ ...stored, user });
        }
      })
      .catch(() => {
        if (mounted) {
          setActiveSession(null);
        }
      })
      .finally(() => {
        if (mounted) setCheckingSession(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const onLoginSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    setStatusMessage(null);
    try {
      const session = await loginWithEmail(
        values.email,
        values.password,
        values.rememberMe
      );
      setActiveSession(session);
      setStatusMessage("Signed in successfully. Redirecting to dashboard...");
      router.push("/");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Authentication failed.");
    }
  };

  const onResetSubmit = async (values: ResetFormValues) => {
    setServerError(null);
    setStatusMessage(null);
    try {
      const msg = await requestPasswordReset(values.email);
      setStatusMessage(msg);
    } catch (err) {
      setServerError(
        err instanceof Error ? err.message : "Could not send password reset email."
      );
    }
  };

  const handleLogout = async () => {
    setServerError(null);
    setStatusMessage(null);
    await logoutAuthSession();
    setActiveSession(null);
    setStatusMessage("You have been signed out.");
  };

  return (
    <div className="mx-auto flex min-h-[75vh] max-w-md flex-col justify-center py-6">
      <Card className="overflow-hidden border-[#C59B43]/35 bg-[#FFFFFF]/95 p-6 shadow-xl md:p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#C59B43]/45 bg-[#141D2F] p-1.5 shadow-[0_0_16px_rgba(197,155,67,0.2)]">
            <img
              src="/images/verdict-reason-logo.png"
              alt="VerdictReason logo"
              className="h-full w-full object-contain"
            />
          </div>
          <h1 className="font-serif-display text-2xl font-bold text-[#0F233A]">
            VerdictReason
          </h1>
          <p className="mt-1 text-xs text-[#475569]">
            {mode === "login"
              ? "Sign in to your legal research account"
              : "Reset your account password"}
          </p>
        </div>

        {serverError && (
          <Alert variant="warning" className="mb-4 text-xs">
            {serverError}
          </Alert>
        )}

        {statusMessage && (
          <Alert variant="info" className="mb-4 flex items-center gap-2 text-xs">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-[#166534]" />
            <span>{statusMessage}</span>
          </Alert>
        )}

        {checkingSession ? (
          <div className="flex items-center justify-center gap-2 py-8 text-xs text-[#475569]">
            <Loader2 className="h-4 w-4 animate-spin text-[#A8792A]" />
            <span>Checking session...</span>
          </div>
        ) : activeSession ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-[#E5E2DA] bg-[#FAF8F3] p-4 text-center">
              <p className="text-xs font-medium text-[#475569]">Signed in as</p>
              <p className="mt-0.5 text-sm font-semibold text-[#0F233A]">
                {activeSession.user.email || activeSession.user.id}
              </p>
            </div>
            <Link href="/" className="block">
              <Button type="button" className="w-full">
                <span>Continue to Dashboard</span>
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Button
              type="button"
              variant="outline"
              onClick={handleLogout}
              className="w-full"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign Out</span>
            </Button>
          </div>
        ) : mode === "login" ? (
          <form
            onSubmit={loginForm.handleSubmit(onLoginSubmit)}
            className="space-y-4"
            noValidate
          >
            <div>
              <label
                htmlFor="login-email"
                className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
              >
                Email Address
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  placeholder="researcher@example.com"
                  className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-[#FAF8F3] pl-10 pr-3 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
                  {...loginForm.register("email")}
                />
              </div>
              {loginForm.formState.errors.email && (
                <p className="mt-1 text-xs font-medium text-[#991B1B]">
                  {loginForm.formState.errors.email.message}
                </p>
              )}
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
              >
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-[#FAF8F3] pl-10 pr-11 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
                  {...loginForm.register("password")}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-2 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-[#475569] hover:bg-[#E5E2DA]/40 hover:text-[#0F233A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#A8792A]"
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
              {loginForm.formState.errors.password && (
                <p className="mt-1 text-xs font-medium text-[#991B1B]">
                  {loginForm.formState.errors.password.message}
                </p>
              )}
            </div>

            <div className="flex items-center justify-between gap-2 text-xs">
              <label className="inline-flex cursor-pointer items-center gap-2 text-[#475569]">
                <input
                  type="checkbox"
                  className="h-4 w-4 rounded border-[#E5E2DA] text-[#0F233A] focus:ring-[#A8792A]"
                  {...loginForm.register("rememberMe")}
                />
                <span>Remember me</span>
              </label>
              <button
                type="button"
                onClick={() => {
                  setServerError(null);
                  setStatusMessage(null);
                  setMode("forgot");
                }}
                className="font-medium text-[#A8792A] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#A8792A] rounded"
              >
                Forgot password?
              </button>
            </div>

            <Button
              type="submit"
              disabled={loginForm.formState.isSubmitting}
              className="w-full"
            >
              {loginForm.formState.isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Signing in...</span>
                </>
              ) : (
                <span>Sign In</span>
              )}
            </Button>
          </form>
        ) : (
          <form
            onSubmit={resetForm.handleSubmit(onResetSubmit)}
            className="space-y-4"
            noValidate
          >
            <div>
              <label
                htmlFor="reset-email"
                className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
              >
                Registered Email Address
              </label>
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                <input
                  id="reset-email"
                  type="email"
                  autoComplete="email"
                  placeholder="researcher@example.com"
                  className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-[#FAF8F3] pl-10 pr-3 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
                  {...resetForm.register("email")}
                />
              </div>
              {resetForm.formState.errors.email && (
                <p className="mt-1 text-xs font-medium text-[#991B1B]">
                  {resetForm.formState.errors.email.message}
                </p>
              )}
            </div>

            <Button
              type="submit"
              disabled={resetForm.formState.isSubmitting}
              className="w-full"
            >
              {resetForm.formState.isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Sending reset link...</span>
                </>
              ) : (
                <span>Send Reset Link</span>
              )}
            </Button>

            <button
              type="button"
              onClick={() => {
                setServerError(null);
                setStatusMessage(null);
                setMode("login");
              }}
              className="block w-full text-center text-xs font-medium text-[#475569] hover:text-[#0F233A]"
            >
              Back to Sign In
            </button>
          </form>
        )}

        <div className="mt-6 border-t border-[#E5E2DA] pt-4 text-center">
          <Link
            href="/"
            className="inline-flex items-center gap-1 text-xs font-medium text-[#475569] hover:text-[#A8792A]"
          >
            <span>Continue to public workspace without signing in</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </Card>

      <DisclaimerFooter />
    </div>
  );
}
