import type { Ref } from "@/lib/api/types";
import { TYPE_COLORS } from "@/lib/format";

export function TypeBadge({ type, size = "md" }: { type: Ref; size?: "sm" | "md" }) {
  const color = TYPE_COLORS[type.identifier] ?? { bg: "#777", fg: "#fff" };
  return (
    <span
      className={`inline-flex items-center justify-center rounded-full font-semibold uppercase tracking-wide ${
        size === "sm" ? "px-2 py-0.5 text-[10px]" : "px-3 py-1 text-xs"
      }`}
      style={{ backgroundColor: color.bg, color: color.fg }}
    >
      {type.name}
    </span>
  );
}
