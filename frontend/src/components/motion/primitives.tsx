"use client";

import { useEffect, useState, type ReactNode } from "react";
import {
  AnimatePresence,
  motion,
  useReducedMotion,
  type Transition,
  type Variants,
} from "framer-motion";
import {
  CheckCircle2,
  CircleDashed,
  Loader2,
  SkipForward,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * "Judicial Gravitas" motion physics — deliberate, dignified, crisp, zero overshoot.
 */
export const MACRO_SPRING: Transition = {
  type: "spring",
  stiffness: 180,
  damping: 24,
  mass: 0.8,
};

export const MICRO_SPRING: Transition = {
  type: "spring",
  stiffness: 300,
  damping: 28,
};

export const STAGGER_INTERVAL = 0.1;

export function PageTransition({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      initial={{ opacity: 0.92, y: 22 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

const defaultContainerVariants: Variants = {
  hidden: {},
  visible: {
    transition: {
      staggerChildren: STAGGER_INTERVAL,
    },
  },
};

const defaultItemVariants: Variants = {
  hidden: { opacity: 0, y: 34 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] },
  },
};

export function StaggerContainer({
  children,
  className,
  delay = 0,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      variants={{
        hidden: {},
        visible: {
          transition: {
            staggerChildren: STAGGER_INTERVAL,
            delayChildren: delay,
          },
        },
      }}
      initial="hidden"
      animate="visible"
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div variants={defaultItemVariants} className={className}>
      {children}
    </motion.div>
  );
}

export function AnimatedCard({
  children,
  className,
  delay = 0,
  initialY = 0,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
  initialY?: number;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      initial={initialY ? { opacity: 0, y: initialY } : { opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1], delay }}
      whileHover={{ y: -6, transition: MICRO_SPRING }}
      className={cn(
        "transition-all duration-300 hover:border-[#D4AF37]/80 hover:shadow-[0_12px_28px_rgba(212,175,55,0.16)]",
        className
      )}
    >
      {children}
    </motion.div>
  );
}

export type TimelineStageStatus =
  | "completed"
  | "running"
  | "failed"
  | "skipped"
  | "pending";

export function TimelineNode({
  label,
  status,
  detail,
  index,
  isLast,
  badge,
}: {
  label: string;
  status: TimelineStageStatus;
  detail?: string | null;
  index: number;
  isLast: boolean;
  badge: ReactNode;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  return (
    <motion.li
      initial={prefersReduced ? false : { opacity: 0, x: -6 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ ...MICRO_SPRING, delay: prefersReduced ? 0 : index * 0.035 }}
      className="relative flex gap-3 pb-3.5 last:pb-0"
    >
      {!isLast && (
        <span
          aria-hidden="true"
          className="absolute left-[11px] top-6 bottom-0 w-px overflow-hidden bg-[#334155]/45"
        >
          <motion.span
            initial={prefersReduced ? { scaleY: 1 } : { scaleY: 0 }}
            animate={{ scaleY: 1 }}
            transition={{
              duration: prefersReduced ? 0 : 0.28,
              delay: prefersReduced ? 0 : index * 0.04,
            }}
            style={{ transformOrigin: "top" }}
            className={cn(
              "block h-full w-full",
              status === "completed"
                ? "bg-[#4ADE80]/55"
                : status === "failed"
                ? "bg-[#FCA5A5]/55"
                : "bg-[#334155]"
            )}
          />
        </span>
      )}

      <motion.span
        initial={prefersReduced ? false : { scale: 0.85, opacity: 0.7 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ ...MICRO_SPRING, delay: prefersReduced ? 0 : index * 0.035 }}
        className="relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[#334155] bg-[#0F172A]"
      >
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={status}
            initial={prefersReduced ? false : { scale: 0.75, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={prefersReduced ? undefined : { scale: 0.75, opacity: 0 }}
            transition={{ duration: 0.16 }}
            className="flex items-center justify-center"
          >
            {status === "completed" ? (
              <CheckCircle2 className="h-4 w-4 text-[#4ADE80]" aria-hidden="true" />
            ) : status === "running" ? (
              <Loader2 className="h-4 w-4 animate-spin text-[#FBBF24]" aria-hidden="true" />
            ) : status === "failed" ? (
              <XCircle className="h-4 w-4 text-[#FCA5A5]" aria-hidden="true" />
            ) : status === "skipped" ? (
              <SkipForward className="h-4 w-4 text-[#94A3B8]" aria-hidden="true" />
            ) : (
              <CircleDashed className="h-4 w-4 text-[#64748B]" aria-hidden="true" />
            )}
          </motion.span>
        </AnimatePresence>
      </motion.span>

      <div className="min-w-0 flex-1 pt-0.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-semibold text-[#F8FAFC]">{label}</span>
          {badge}
        </div>
        <p className="mt-0.5 text-[11px] leading-relaxed text-[#CBD5E1]">
          {detail || "Not available"}
        </p>
      </div>
    </motion.li>
  );
}

export function SkeletonLoader({
  className,
  lines = 2,
}: {
  className?: string;
  lines?: number;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;

  return (
    <div
      aria-busy="true"
      aria-label="Loading content"
      className={cn(
        "rounded-2xl border border-[#C59B43]/25 bg-[#14100D]/85 p-5",
        className
      )}
    >
      <motion.div
        animate={prefersReduced ? undefined : { opacity: [0.45, 0.8, 0.45] }}
        transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
        className="space-y-3"
      >
        <div className="h-4 w-2/5 rounded bg-[#C59B43]/20" />
        {Array.from({ length: lines }).map((_, idx) => (
          <div
            key={idx}
            className={cn(
              "h-3 rounded bg-[#334155]/70",
              idx === lines - 1 ? "w-4/6" : "w-full"
            )}
          />
        ))}
      </motion.div>
    </div>
  );
}

export function AnimatedButton({
  children,
  className,
  disabled,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  if (prefersReduced || disabled) {
    return <div className={className}>{children}</div>;
  }
  return (
    <motion.div
      whileHover={{ y: -3, scale: 1.02 }}
      whileTap={{ scale: 0.97 }}
      transition={MICRO_SPRING}
      className={cn("inline-flex", className)}
    >
      {children}
    </motion.div>
  );
}

export function RevealSection({
  children,
  className,
  delay = 0,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  if (prefersReduced) {
    return <section className={className}>{children}</section>;
  }
  return (
    <motion.section
      initial={{ opacity: 0.92, y: 28 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.55, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.section>
  );
}

export function AnimatedAccordion({
  open,
  children,
  className,
}: {
  open: boolean;
  children: ReactNode;
  className?: string;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.div
          initial={prefersReduced ? { opacity: 1 } : { opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          exit={prefersReduced ? { opacity: 0 } : { opacity: 0, height: 0 }}
          transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          className={cn("overflow-hidden", className)}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function AnimatedStatusIndicator({
  label,
  tone = "green",
  className,
}: {
  label: string;
  tone?: "green" | "gold";
  className?: string;
}) {
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  const dotColor = tone === "green" ? "bg-[#4ADE80]" : "bg-[#E7C68E]";
  return (
    <span className={cn("inline-flex items-center gap-1.5", className)}>
      <span className="relative flex h-2 w-2 items-center justify-center">
        <motion.span
          animate={
            prefersReduced
              ? undefined
              : { scale: [1, 1.9, 1], opacity: [0.7, 0, 0.7] }
          }
          transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
          className={cn(
            "absolute h-2 w-2 rounded-full",
            dotColor,
            prefersReduced && "hidden"
          )}
        />
        <span className={cn("relative h-1.5 w-1.5 rounded-full", dotColor)} />
      </span>
      <span>{label}</span>
    </span>
  );
}

export const AnimatedPage = PageTransition;

export { defaultContainerVariants, defaultItemVariants };
