import type { Transition, Variants } from "framer-motion";

/**
 * Shared VerdictReason motion presets — visibly noticeable, dignified judicial pacing.
 */
export const EASE_JUDICIAL = [0.22, 1, 0.36, 1] as const;

export const VIEWPORT_ONCE = {
  once: true,
  amount: "some",
} as const;

export const TRANSITION_SMOOTH: Transition = {
  duration: 0.55,
  ease: EASE_JUDICIAL,
};

export const fadeUpVariant: Variants = {
  hidden: { opacity: 0.92, y: 28 },
  visible: {
    opacity: 1,
    y: 0,
    transition: TRANSITION_SMOOTH,
  },
};

export const floatingCardVariant: Variants = {
  hidden: { opacity: 0.92, y: 32, scale: 0.98 },
  visible: (index = 0) => ({
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      duration: 0.5,
      delay: Math.min(index * 0.1, 0.5),
      ease: EASE_JUDICIAL,
    },
  }),
};

export const staggerContainerVariant: Variants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: 0.1,
    },
  },
};

export const staggerItemVariant: Variants = {
  hidden: { opacity: 0, y: 32 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.48,
      ease: EASE_JUDICIAL,
    },
  },
};
