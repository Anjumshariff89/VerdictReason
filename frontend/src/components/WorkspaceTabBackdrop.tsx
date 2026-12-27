"use client";

import { motion, useMotionValue, useReducedMotion, useSpring } from "framer-motion";
import React, { useEffect, useState } from "react";

const TAB_BACKGROUNDS: Record<string, { src: string; position: string }> = {
  "/search": { src: "/images/hero-justice-dark.jpg", position: "object-center" },
  "/analysis": { src: "/images/hero-chambers-dark.jpg", position: "object-center" },
  "/explorer": { src: "/images/courthouse-bg.jpg", position: "object-center" },
  "/case": { src: "/images/courthouse-bg.jpg", position: "object-top" },
  "/compare": { src: "/images/dashboard-hero-bg.jpg", position: "object-right" },
  "/resources": { src: "/images/hero-chambers-dark.jpg", position: "object-bottom" },
  "/history": { src: "/images/courthouse-bg.jpg", position: "object-bottom" },
  "/saved": { src: "/images/hero-justice-dark.jpg", position: "object-top" },
  "/reports": { src: "/images/hero-chambers-dark.jpg", position: "object-top" },
};

/**
 * Renders a distinct, legal-themed cinematic background for each workspace tab
 * with ambient gold radial breathing, subtle diagonal shimmer, and pointer parallax.
 */
export function WorkspaceTabBackdrop({ route }: { route: string }) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  const rawX = useMotionValue(0);
  const rawY = useMotionValue(0);
  const pointerX = useSpring(rawX, { stiffness: 70, damping: 24 });
  const pointerY = useSpring(rawY, { stiffness: 70, damping: 24 });

  useEffect(() => {
    if (prefersReduced || typeof window === "undefined") return;
    if (!window.matchMedia("(pointer: fine)").matches) return;
    const onMove = (e: PointerEvent) => {
      rawX.set((e.clientX / window.innerWidth - 0.5) * -10);
      rawY.set((e.clientY / window.innerHeight - 0.5) * -8);
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => window.removeEventListener("pointermove", onMove);
  }, [prefersReduced, rawX, rawY]);

  const bg = TAB_BACKGROUNDS[route] || {
    src: "/images/hero-justice-dark.jpg",
    position: "object-center",
  };

  return (
    <div
      aria-hidden="true"
      className="no-print pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#090D16]"
    >
      <motion.img
        key={bg.src}
        src={bg.src}
        alt=""
        initial={{ opacity: 0, scale: 1.02 }}
        animate={
          prefersReduced
            ? { opacity: 0.34, scale: 1 }
            : {
                opacity: 0.34,
                scale: [1.02, 1.06, 1.02],
              }
        }
        style={{
          x: prefersReduced ? 0 : pointerX,
          y: prefersReduced ? 0 : pointerY,
        }}
        transition={
          prefersReduced
            ? { duration: 0.4 }
            : {
                opacity: { duration: 0.7 },
                scale: { duration: 28, repeat: Infinity, ease: "easeInOut" },
              }
        }
        className={`h-full w-full object-cover ${bg.position} will-change-transform`}
      />

      {/* Deep Navy / Black Vignette */}
      <div className="absolute inset-0 bg-gradient-to-b from-[#090D16]/80 via-[#0B111E]/78 to-[#070A12]/92" />

      {/* Breathing Burnished-Gold Radial Glow */}
      <motion.div
        animate={
          prefersReduced
            ? undefined
            : { opacity: [0.65, 1, 0.65], scale: [1, 1.07, 1] }
        }
        transition={{ duration: 11, repeat: Infinity, ease: "easeInOut" }}
        className="absolute inset-0 bg-[radial-gradient(ellipse_at_75%_18%,rgba(212,175,55,0.18)_0%,transparent_60%)]"
      />

      {/* Subtle Diagonal Gold Shimmer */}
      <motion.div
        animate={prefersReduced ? undefined : { x: ["-45%", "145%"] }}
        transition={{ duration: 18, repeat: Infinity, ease: "linear" }}
        className={
          prefersReduced
            ? "hidden"
            : "absolute -inset-y-20 w-1/3 rotate-12 bg-gradient-to-r from-transparent via-[#D4AF37]/[0.05] to-transparent"
        }
      />

      {/* Fine Architectural Gold Hairline Frame */}
      <div className="absolute inset-x-4 top-20 bottom-4 hidden rounded-3xl border border-[#C59B43]/12 lg:block" />
    </div>
  );
}
