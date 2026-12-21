import { Badge } from "@/components/ui/badge";

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const norm = (outcome || "").trim() || "Unknown";
  const lower = norm.toLowerCase();

  let semanticClass =
    "border-[#E2E8F0] bg-[#F8FAFC] text-[#334E68]";

  if (lower === "granted") {
    semanticClass = "border-[#1E6F50]/30 bg-[#ECFDF5] text-[#1E6F50]";
  } else if (lower === "rejected") {
    semanticClass = "border-[#9B2C2C]/30 bg-[#FEF2F2] text-[#9B2C2C]";
  } else if (lower === "cancelled" || lower === "canceled") {
    semanticClass = "border-[#B4833E]/40 bg-[#FEF3E2] text-[#92400E]";
  }

  return (
    <Badge className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${semanticClass}`}>
      {norm}
    </Badge>
  );
}
