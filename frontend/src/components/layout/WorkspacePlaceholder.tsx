import type { LucideIcon } from "lucide-react";

interface WorkspacePlaceholderProps {
  icon: LucideIcon;
  eyebrow: string;
  title: string;
  description: string;
  detailTitle: string;
  detailDescription: string;
}

export default function WorkspacePlaceholder({
  icon: Icon,
  eyebrow,
  title,
  description,
  detailTitle,
  detailDescription,
}: WorkspacePlaceholderProps) {
  return (
    <div className="space-y-8">

      {/* Page heading */}
      <div>

        <p className="text-xs font-bold tracking-[0.15em] text-blue-600">
          {eyebrow}
        </p>

        <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          {title}
        </h1>

        <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-500 sm:text-base">
          {description}
        </p>

      </div>

      {/* Content introduction */}
      <section className="flex min-h-[300px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">

        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">

          <Icon size={30} />

        </div>

        <h2 className="mt-6 text-lg font-bold text-slate-900">
          {detailTitle}
        </h2>

        <p className="mt-3 max-w-md text-sm leading-6 text-slate-500">
          {detailDescription}
        </p>

      </section>

    </div>
  );
}