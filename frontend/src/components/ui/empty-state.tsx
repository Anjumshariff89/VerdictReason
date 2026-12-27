"use client";

import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";
import { EASE_JUDICIAL } from "@/lib/motion";

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.35, ease: EASE_JUDICIAL }}
    >
      <Card className="flex flex-col items-center justify-center border-[#C59B43]/35 bg-[#0F172A]/90 p-10 text-center text-[#F8FAFC] shadow-xl">
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-[#C59B43]/40 bg-[#1E293B] text-[#E7C68E]">
          <Icon className="h-6 w-6" />
        </div>
        <h3 className="font-serif-display text-lg font-semibold text-[#F8FAFC]">
          {title}
        </h3>
        <p className="mt-1.5 max-w-md text-sm text-[#CBD5E1]">{description}</p>
        {action && <div className="mt-5">{action}</div>}
      </Card>
    </motion.div>
  );
}
