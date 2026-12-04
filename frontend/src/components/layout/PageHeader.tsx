interface PageHeaderProps {
  title: string;
  description: string;
  badgeText?: string;
}

export default function PageHeader({
  title,
  description,
  badgeText = "Demo data",
}: PageHeaderProps) {
  return (
    <header className="mb-5 flex flex-wrap items-start justify-between gap-3 sm:mb-6">
      <div className="min-w-0">
        <h1 className="text-[20px] font-semibold tracking-tight text-slate-900 sm:text-[22px]">
          {title}
        </h1>
        <p className="mt-0.5 text-[13.5px] text-slate-500">{description}</p>
      </div>

      <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-[#f2dca8] bg-[#fef6e6] px-3 py-1 text-xs font-medium text-[#8a5a00]">
        <span className="h-1.5 w-1.5 rounded-full bg-[#d98a16]" />
        {badgeText}
      </span>
    </header>
  );
}
