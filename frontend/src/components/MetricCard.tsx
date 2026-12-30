import type { ReactNode } from "react";

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: ReactNode;
  accent?: "navy" | "emerald" | "amber" | "rose";
}

const ACCENT_CLASSES: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  navy: "border-l-navy-600",
  emerald: "border-l-emerald-600",
  amber: "border-l-amber-500",
  rose: "border-l-rose-600",
};

export function MetricCard({
  title,
  value,
  subtitle,
  icon,
  accent = "navy",
}: MetricCardProps) {
  return (
    <div
      className={`bg-white rounded-xl border border-slate-200 border-l-4 ${ACCENT_CLASSES[accent]} p-5 shadow-sm hover:shadow transition-shadow`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-navy-800 truncate">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {icon && (
          <div className="p-2.5 rounded-lg bg-navy-50 text-navy-600 shrink-0">
            {icon}
          </div>
        )}
      </div>
    </div>
  );
}
