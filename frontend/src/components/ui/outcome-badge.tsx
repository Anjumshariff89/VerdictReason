import { Badge } from "@/components/ui/badge";

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const norm = (outcome || "").trim() || "Unknown";
  const lower = norm.toLowerCase();

  let semanticClass =
    "border-[#CBD5E1] bg-[#F1F5F9] text-[#475569]";

  if (lower === "granted") {
    semanticClass = "border-[#BBF7D0] bg-[#ECFDF3] text-[#166534]";
  } else if (lower === "rejected") {
    semanticClass = "border-[#FECACA] bg-[#FEF2F2] text-[#991B1B]";
  } else if (lower === "cancelled" || lower === "canceled") {
    semanticClass = "border-[#FDE68A] bg-[#FEF3C7] text-[#92400E]";
  }

  return (
    <Badge className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${semanticClass}`}>
      {norm}
    </Badge>
  );
}
