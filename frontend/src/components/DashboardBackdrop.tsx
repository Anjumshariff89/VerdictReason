"use client";

import React, { useEffect, useState } from "react";
import {
  motion,
  useMotionValue,
  useReducedMotion,
  useScroll,
  useSpring,
  useTransform,
} from "framer-motion";

const PARTICLES = [
  { left: "14%", top: "24%", size: 3, duration: 11, delay: 0 },
  { left: "28%", top: "62%", size: 2, duration: 13, delay: 1.2 },
  { left: "46%", top: "36%", size: 2.5, duration: 10, delay: 2.1 },
  { left: "64%", top: "70%", size: 3, duration: 14, delay: 0.7 },
  { left: "78%", top: "28%", size: 2, duration: 12, delay: 1.8 },
  { left: "88%", top: "55%", size: 2.5, duration: 15, delay: 2.6 },
];

/**
 * Ambient judicial backdrop with scroll + pointer parallax, gentle gold radial
 * breathing, diagonal gold shimmer sweep, and restrained floating particles.
 */
export function DashboardBackdrop() {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  const { scrollYProgress } = useScroll();

  const rawX = useMotionValue(0);
  const rawY = useMotionValue(0);
  const pointerX = useSpring(rawX, { stiffness: 70, damping: 24 });
  const pointerY = useSpring(rawY, { stiffness: 70, damping: 24 });

  useEffect(() => {
    if (prefersReduced || typeof window === "undefined") return;
    if (!window.matchMedia("(pointer: fine)").matches) return;
    const onMove = (e: PointerEvent) => {
      const nx = (e.clientX / window.innerWidth - 0.5) * -14;
      const ny = (e.clientY / window.innerHeight - 0.5) * -10;
      rawX.set(nx);
      rawY.set(ny);
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => window.removeEventListener("pointermove", onMove);
  }, [prefersReduced, rawX, rawY]);

  const imgScale = useTransform(scrollYProgress, [0, 1], [1.03, prefersReduced ? 1.03 : 1.1]);
  const imgY = useTransform(scrollYProgress, [0, 1], ["0%", prefersReduced ? "0%" : "-6%"]);
  const scrimOpacity = useTransform(scrollYProgress, [0, 0.45, 1], [0.56, 0.78, 0.88]);

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#14100C]"
    >
      {/* Full-bleed Photorealistic Judicial Scene with Scroll + Pointer Parallax + Slow Cinematic Zoom */}
      <motion.div
        animate={prefersReduced ? undefined : { scale: [1, 1.045, 1] }}
        transition={{ duration: 28, repeat: Infinity, ease: "easeInOut" }}
        className="h-[112%] w-full will-change-transform"
      >
        <motion.img
          src="/images/judicial-hero-bg.jpg"
          alt=""
          style={{
            scale: imgScale,
            y: imgY,
            x: prefersReduced ? 0 : pointerX,
            translateY: prefersReduced ? 0 : pointerY,
          }}
          className="h-full w-full object-cover object-center will-change-transform"
        />
      </motion.div>

      {/* Dynamic Dark Mahogany Scrim for Crisp Foreground Contrast */}
      <motion.div
        style={{ opacity: scrimOpacity }}
        className="absolute inset-0 bg-[#14100C]"
      />

      {/* Breathing Burnished-Gold Radial Glow */}
      <motion.div
        animate={
          prefersReduced
            ? undefined
            : { opacity: [0.65, 1, 0.65], scale: [1, 1.08, 1] }
        }
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
        className="absolute inset-0 bg-[radial-gradient(ellipse_at_50%_22%,rgba(212,175,55,0.22)_0%,rgba(20,16,12,0.35)_55%,rgba(12,9,7,0.88)_100%)]"
      />

      {/* Diagonal Gold Shimmer Sweep */}
      <motion.div
        animate={prefersReduced ? undefined : { x: ["-45%", "145%"] }}
        transition={{ duration: 16, repeat: Infinity, ease: "linear" }}
        className={
          prefersReduced
            ? "hidden"
            : "absolute -inset-y-20 w-1/3 rotate-12 bg-gradient-to-r from-transparent via-[#D4AF37]/[0.07] to-transparent"
        }
      />

      {/* Restrained Floating Gold Motes */}
      {PARTICLES.map((p, idx) => (
        <motion.span
          key={idx}
          style={{
            left: p.left,
            top: p.top,
            width: p.size,
            height: p.size,
          }}
          animate={
            prefersReduced
              ? undefined
              : {
                  y: [0, -26, 0],
                  opacity: [0.15, 0.55, 0.15],
                }
          }
          transition={{
            duration: p.duration,
            delay: p.delay,
            repeat: Infinity,
            ease: "easeInOut",
          }}
          className={
            prefersReduced
              ? "hidden"
              : "absolute rounded-full bg-[#E7C68E] shadow-[0_0_8px_rgba(231,198,142,0.55)]"
          }
        />
      ))}

      {/* Subtle Architectural Frame Lines */}
      <div className="absolute inset-x-6 top-20 bottom-6 hidden rounded-3xl border border-[#C59B43]/15 lg:block" />
    </div>
  );
}
