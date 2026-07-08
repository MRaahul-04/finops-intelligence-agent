import { cn } from "@/lib/utils";

const toneMap = {
  neutral: "border-white/10 bg-white/10 text-slate-200",
  cyan: "border-cyan-300/20 bg-cyan-300/10 text-cyan-100",
  amber: "border-amber-300/20 bg-amber-300/10 text-amber-100",
  rose: "border-rose-300/20 bg-rose-300/10 text-rose-100",
  emerald: "border-emerald-300/20 bg-emerald-300/10 text-emerald-100",
  violet: "border-violet-300/20 bg-violet-300/10 text-violet-100",
};

export function Badge({ tone = "neutral", className, children }: { tone?: keyof typeof toneMap; className?: string; children: React.ReactNode }) {
  return <span className={cn("inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-medium", toneMap[tone], className)}>{children}</span>;
}
