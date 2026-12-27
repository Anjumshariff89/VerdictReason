"use client";

import React, { Component, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useReducedMotion } from "framer-motion";
import { DashboardBackdrop } from "@/components/DashboardBackdrop";
import type { ScrollChoreographyState } from "@/hooks/useLenisGsap";

const JudicialCoreScene = dynamic(
  () =>
    import("@/components/three/JudicialCoreScene").then(
      (mod) => mod.JudicialCoreScene
    ),
  {
    ssr: false,
    loading: () => <DashboardBackdrop />,
  }
);

interface ErrorBoundaryState {
  hasError: boolean;
}

class WebGLErrorBoundary extends Component<
  { children: React.ReactNode; fallback: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode; fallback: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

function detectWebGLSupport(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    const gl =
      canvas.getContext("webgl2", { failIfMajorPerformanceCaveat: false }) ||
      canvas.getContext("webgl", { failIfMajorPerformanceCaveat: false }) ||
      canvas.getContext("experimental-webgl");
    return Boolean(gl);
  } catch {
    return false;
  }
}

/**
 * Renders the interactive 3D JudicialCoreScene when WebGL is supported and
 * prefers-reduced-motion is not active; otherwise falls back cleanly to DashboardBackdrop.
 */
export function WebGLFallbackBoundary({
  scrollStateRef,
}: {
  scrollStateRef?: React.MutableRefObject<ScrollChoreographyState>;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  const [webglOk, setWebglOk] = useState<boolean | null>(null);
  const [contextLost, setContextLost] = useState(false);

  useEffect(() => {
    setMounted(true);
    setWebglOk(detectWebGLSupport());
  }, []);

  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  if (prefersReduced || webglOk === false || contextLost) {
    return <DashboardBackdrop />;
  }

  if (webglOk === null) {
    return <DashboardBackdrop />;
  }

  return (
    <WebGLErrorBoundary fallback={<DashboardBackdrop />}>
      <JudicialCoreScene
        onContextLost={() => setContextLost(true)}
        scrollStateRef={scrollStateRef}
      />
    </WebGLErrorBoundary>
  );
}
