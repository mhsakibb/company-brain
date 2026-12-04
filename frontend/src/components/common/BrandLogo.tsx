import { cn } from "@/lib/utils";

interface BrandLogoProps {
  className?: string;
  compact?: boolean;
}

export default function BrandLogo({
  className,
  compact = false,
}: BrandLogoProps) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-white text-[11px] font-bold tracking-tight text-[#0c1627] shadow-xs">
        CB
      </span>
      <span
        className={cn(
          "font-semibold tracking-tight text-white",
          compact ? "text-sm" : "text-[15px]"
        )}
      >
        Company Brain
      </span>
    </div>
  );
}
