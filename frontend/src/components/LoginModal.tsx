"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Lock,
  Mail,
  UserPlus,
  X,
} from "lucide-react";
import React, { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import {
  loginWithEmail,
  registerWithEmail,
  requestPasswordReset,
} from "@/lib/auth";
import { EASE_JUDICIAL } from "@/lib/motion";

const authSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
  rememberMe: z.boolean(),
});

const resetSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
});

type AuthFormValues = z.infer<typeof authSchema>;
type ResetFormValues = z.infer<typeof resetSchema>;

export function LoginModal() {
  const { modalOpen, closeLoginModal, completeAuth, pendingDestination } =
    useAuth();
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const authForm = useForm<AuthFormValues>({
    resolver: zodResolver(authSchema),
    defaultValues: { email: "", password: "", rememberMe: true },
  });

  const resetForm = useForm<ResetFormValues>({
    resolver: zodResolver(resetSchema),
    defaultValues: { email: "" },
  });

  useEffect(() => {
    if (!modalOpen) return;
    setServerError(null);
    setStatusMessage(null);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeLoginModal();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [modalOpen, closeLoginModal]);

  const switchMode = (next: "login" | "register" | "forgot") => {
    setServerError(null);
    setStatusMessage(null);
    setMode(next);
  };

  const onAuthSubmit = async (values: AuthFormValues) => {
    setServerError(null);
    setStatusMessage(null);
    try {
      if (mode === "login") {
        const session = await loginWithEmail(
          values.email,
          values.password,
          values.rememberMe
        );
        completeAuth(session);
      } else {
        const res = await registerWithEmail(
          values.email,
          values.password,
          values.rememberMe
        );
        if (res.session) {
          completeAuth(res.session);
        } else {
          setStatusMessage(
            res.message ||
              "Account created. Please check your email to confirm your address before signing in."
          );
          setMode("login");
        }
      }
    } catch (err) {
      setServerError(
        err instanceof Error ? err.message : "Authentication failed."
      );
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
        err instanceof Error
          ? err.message
          : "Could not send password reset email."
      );
    }
  };

  return (
    <AnimatePresence>
      {modalOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          onClick={(e) => {
            if (e.target === e.currentTarget) closeLoginModal();
          }}
          role="dialog"
          aria-modal="true"
          aria-labelledby="vr-login-modal-title"
          className="no-print fixed inset-0 z-50 flex items-center justify-center bg-[#090D16]/75 p-4 backdrop-blur-sm"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 10 }}
            transition={{ duration: 0.24, ease: EASE_JUDICIAL }}
            className="relative w-full max-w-md overflow-hidden rounded-2xl border border-[#C59B43]/45 bg-[#FAF8F3] p-6 text-[#0F233A] shadow-2xl md:p-7"
          >
            <button
              type="button"
              onClick={closeLoginModal}
              aria-label="Close login modal"
              className="absolute right-4 top-4 inline-flex h-9 w-9 items-center justify-center rounded-lg text-[#475569] transition-colors hover:bg-[#E5E2DA]/60 hover:text-[#0F233A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C59B43]"
            >
              <X className="h-4 w-4" />
            </button>

            <div className="mb-5 flex flex-col items-center text-center">
              <div className="mb-2.5 flex h-12 w-12 items-center justify-center rounded-xl border border-[#C59B43]/45 bg-[#141D2F] p-1.5 shadow-[0_0_14px_rgba(197,155,67,0.2)]">
                <img
                  src="/images/verdict-reason-logo.png"
                  alt="VerdictReason logo"
                  className="h-full w-full object-contain"
                />
              </div>
              <h2
                id="vr-login-modal-title"
                className="font-serif-display text-xl font-bold text-[#0F233A]"
              >
                {mode === "login"
                  ? "Sign In to VerdictReason"
                  : mode === "register"
                  ? "Create VerdictReason Account"
                  : "Reset Password"}
              </h2>
              <p className="mt-1 text-xs text-[#475569]">
                {pendingDestination
                  ? "Sign in to continue to your selected research feature."
                  : "Access grounded bail reasoning tools and saved research."}
              </p>
            </div>

            {serverError && (
              <Alert variant="warning" className="mb-4 text-xs">
                {serverError}
              </Alert>
            )}

            {statusMessage && (
              <Alert
                variant="info"
                className="mb-4 flex items-center gap-2 text-xs"
              >
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#166534]" />
                <span>{statusMessage}</span>
              </Alert>
            )}

            {mode === "forgot" ? (
              <form
                onSubmit={resetForm.handleSubmit(onResetSubmit)}
                className="space-y-4"
                noValidate
              >
                <div>
                  <label
                    htmlFor="modal-reset-email"
                    className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
                  >
                    Registered Email Address
                  </label>
                  <div className="relative">
                    <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                    <input
                      id="modal-reset-email"
                      type="email"
                      autoComplete="email"
                      placeholder="researcher@example.com"
                      className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-white pl-10 pr-3 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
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

                <div className="flex items-center justify-between pt-1 text-xs">
                  <button
                    type="button"
                    onClick={() => switchMode("login")}
                    className="font-medium text-[#A8792A] hover:underline"
                  >
                    Back to Sign In
                  </button>
                  <button
                    type="button"
                    onClick={closeLoginModal}
                    className="text-[#475569] hover:text-[#0F233A]"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <form
                onSubmit={authForm.handleSubmit(onAuthSubmit)}
                className="space-y-4"
                noValidate
              >
                <div>
                  <label
                    htmlFor="modal-auth-email"
                    className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
                  >
                    Email Address
                  </label>
                  <div className="relative">
                    <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                    <input
                      id="modal-auth-email"
                      type="email"
                      autoComplete="email"
                      placeholder="researcher@example.com"
                      className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-white pl-10 pr-3 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
                      {...authForm.register("email")}
                    />
                  </div>
                  {authForm.formState.errors.email && (
                    <p className="mt-1 text-xs font-medium text-[#991B1B]">
                      {authForm.formState.errors.email.message}
                    </p>
                  )}
                </div>

                <div>
                  <label
                    htmlFor="modal-auth-password"
                    className="mb-1.5 block text-xs font-semibold text-[#0F233A]"
                  >
                    Password
                  </label>
                  <div className="relative">
                    <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#475569]" />
                    <input
                      id="modal-auth-password"
                      type={showPassword ? "text" : "password"}
                      autoComplete={
                        mode === "login" ? "current-password" : "new-password"
                      }
                      placeholder="Minimum 6 characters"
                      className="h-11 w-full rounded-xl border border-[#E5E2DA] bg-white pl-10 pr-11 text-sm text-[#0F233A] placeholder:text-[#475569]/65 focus:border-[#A8792A] focus:outline-none focus:ring-2 focus:ring-[#A8792A]/25"
                      {...authForm.register("password")}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={
                        showPassword ? "Hide password" : "Show password"
                      }
                      className="absolute right-2 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-[#475569] hover:bg-[#E5E2DA]/50 hover:text-[#0F233A]"
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" />
                      ) : (
                        <Eye className="h-4 w-4" />
                      )}
                    </button>
                  </div>
                  {authForm.formState.errors.password && (
                    <p className="mt-1 text-xs font-medium text-[#991B1B]">
                      {authForm.formState.errors.password.message}
                    </p>
                  )}
                </div>

                <div className="flex items-center justify-between gap-2 text-xs">
                  <label className="inline-flex cursor-pointer items-center gap-2 text-[#475569]">
                    <input
                      type="checkbox"
                      className="h-4 w-4 rounded border-[#E5E2DA] text-[#0F233A] focus:ring-[#A8792A]"
                      {...authForm.register("rememberMe")}
                    />
                    <span>Remember me</span>
                  </label>
                  {mode === "login" && (
                    <button
                      type="button"
                      onClick={() => switchMode("forgot")}
                      className="font-medium text-[#A8792A] hover:underline"
                    >
                      Forgot password?
                    </button>
                  )}
                </div>

                <Button
                  type="submit"
                  disabled={authForm.formState.isSubmitting}
                  className="w-full"
                >
                  {authForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>
                        {mode === "login"
                          ? "Signing in..."
                          : "Creating account..."}
                      </span>
                    </>
                  ) : mode === "login" ? (
                    <span>Sign In</span>
                  ) : (
                    <>
                      <UserPlus className="h-4 w-4" />
                      <span>Create Account</span>
                    </>
                  )}
                </Button>

                <div className="flex items-center justify-between border-t border-[#E5E2DA] pt-3 text-xs">
                  <button
                    type="button"
                    onClick={() =>
                      switchMode(mode === "login" ? "register" : "login")
                    }
                    className="font-medium text-[#A8792A] hover:underline"
                  >
                    {mode === "login"
                      ? "Create Account"
                      : "Already have an account? Sign In"}
                  </button>
                  <button
                    type="button"
                    onClick={closeLoginModal}
                    className="text-[#475569] hover:text-[#0F233A]"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
