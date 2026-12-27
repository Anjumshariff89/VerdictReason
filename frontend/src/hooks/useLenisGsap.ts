"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";

export interface ScrollChoreographyState {
  plateSpread: number;
  filamentOpacity: number;
  ringSeparation: number;
  prismFocus: number;
  plateAlign: number;
  camX: number;
  camY: number;
  camZ: number;
  camRotY: number;
}

export const INITIAL_SCROLL_CHOREOGRAPHY: ScrollChoreographyState = {
  plateSpread: 0,
  filamentOpacity: 0.36,
  ringSeparation: 0,
  prismFocus: 0,
  plateAlign: 0,
  camX: 0,
  camY: 0.25,
  camZ: 6.2,
  camRotY: 0,
};

/**
 * Manages a single scoped Lenis smooth-scroll instance and GSAP ScrollTrigger
 * timeline on the homepage (`/`), mutating `scrollStateRef` directly without
 * triggering React re-renders. Cleans up strictly via `ctx.revert()` and `lenis.destroy()`.
 */
export function useLenisGsap(
  containerRef: React.RefObject<HTMLDivElement | null>,
  prefersReduced: boolean | null
) {
  const scrollStateRef = useRef<ScrollChoreographyState>({
    ...INITIAL_SCROLL_CHOREOGRAPHY,
  });

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (prefersReduced) {
      Object.assign(scrollStateRef.current, INITIAL_SCROLL_CHOREOGRAPHY);
      return;
    }

    const container = containerRef.current;
    if (!container) return;

    gsap.registerPlugin(ScrollTrigger);

    const lenis = new Lenis({
      lerp: 0.085,
      smoothWheel: true,
    });

    const onLenisScroll = () => {
      ScrollTrigger.update();
    };
    lenis.on("scroll", onLenisScroll);

    const onTick = (time: number) => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(onTick);

    const state = scrollStateRef.current;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: {
          trigger: container,
          start: "top top",
          end: "bottom bottom",
          scrub: 0.85,
        },
      });

      // Scene 1 -> Scene 2: Evidence Discovery (plates separate, filaments glow, gentle orbit)
      tl.to(state, {
        plateSpread: 1,
        filamentOpacity: 0.85,
        camX: 0.85,
        camZ: 5.75,
        camRotY: 0.22,
        duration: 1.5,
      })
        // Scene 2 -> Scene 3: Grounded Retrieval (gyroscopic rings separate to reveal layers)
        .to(state, {
          ringSeparation: 1,
          camX: -0.65,
          camRotY: -0.18,
          duration: 1.6,
        })
        // Scene 3 -> Scene 4: Judicial Reasoning (camera focuses on central prism, rings frame it)
        .to(state, {
          prismFocus: 1,
          camX: 0,
          camY: 0.35,
          camZ: 4.95,
          camRotY: 0,
          duration: 1.4,
        })
        // Scene 4 -> Scene 5: Traceable Citations (evidence plates align into structured arc)
        .to(state, {
          plateAlign: 1,
          ringSeparation: 0.35,
          camZ: 5.8,
          duration: 1.4,
        })
        // Scene 5 -> Scene 6: Reassembly & Final CTA (return smoothly to hero composition)
        .to(state, {
          plateSpread: 0,
          filamentOpacity: 0.36,
          ringSeparation: 0,
          prismFocus: 0,
          plateAlign: 0,
          camX: 0,
          camY: 0.25,
          camZ: 6.2,
          camRotY: 0,
          duration: 1.4,
        });
    }, containerRef);

    return () => {
      ctx.revert();
      gsap.ticker.remove(onTick);
      lenis.off("scroll", onLenisScroll);
      lenis.destroy();
    };
  }, [containerRef, prefersReduced]);

  return scrollStateRef;
}
