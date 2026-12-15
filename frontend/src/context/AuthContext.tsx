"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { useRouter } from "next/navigation";
import {
  clearAuthSession,
  getStoredAuthSession,
  isSafeInternalPath,
  logoutAuthSession,
  verifySessionWithServer,
  type AuthSession,
} from "@/lib/auth";

interface AuthContextValue {
  session: AuthSession | null;
  initializing: boolean;
  modalOpen: boolean;
  pendingDestination: string | null;
  openLoginModal: (destination?: string) => void;
  closeLoginModal: () => void;
  completeAuth: (session: AuthSession) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [session, setSession] = useState<AuthSession | null>(null);
  const [initializing, setInitializing] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [pendingDestination, setPendingDestination] = useState<string | null>(
    null
  );

  useEffect(() => {
    let active = true;
    const stored = getStoredAuthSession();
    if (!stored) {
      setInitializing(false);
      return;
    }

    verifySessionWithServer(stored.access_token)
      .then((user) => {
        if (active) {
          setSession({ ...stored, user });
        }
      })
      .catch(() => {
        clearAuthSession();
        if (active) {
          setSession(null);
        }
      })
      .finally(() => {
        if (active) setInitializing(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === "vr_auth_session_v1") {
        setSession(getStoredAuthSession());
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const openLoginModal = useCallback((destination?: string) => {
    if (isSafeInternalPath(destination)) {
      setPendingDestination(destination);
    }
    setModalOpen(true);
  }, []);

  const closeLoginModal = useCallback(() => {
    setModalOpen(false);
    setPendingDestination(null);
  }, []);

  const completeAuth = useCallback(
    (newSession: AuthSession) => {
      setSession(newSession);
      const target = isSafeInternalPath(pendingDestination)
        ? pendingDestination
        : null;
      setModalOpen(false);
      setPendingDestination(null);
      if (target) {
        router.push(target);
      }
    },
    [pendingDestination, router]
  );

  const logout = useCallback(async () => {
    await logoutAuthSession();
    setSession(null);
    setModalOpen(false);
    setPendingDestination(null);
    router.push("/");
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        session,
        initializing,
        modalOpen,
        pendingDestination,
        openLoginModal,
        closeLoginModal,
        completeAuth,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
