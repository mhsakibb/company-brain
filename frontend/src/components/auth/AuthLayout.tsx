import { Outlet } from "react-router";

import BrandLogo from "@/components/common/BrandLogo";

const HIGHLIGHTS = [
  "Document registry with page-level citations",
  "Your documents stay separate from other users",
  "MCP tools for search and external systems",
];

export default function AuthLayout() {
  return (
    <main className="min-h-screen bg-[#f4f6f9] lg:grid lg:grid-cols-2">
      {/* Left branding panel */}
      <section
        className="hidden flex-col justify-between px-12 py-10 text-white lg:flex xl:px-16 xl:py-12"
        style={{
          background:
            "linear-gradient(145deg, #091526 0%, #0e2440 52%, #153c66 100%)",
        }}
      >
        <BrandLogo />

        <div className="my-auto max-w-[440px]">
          <h1 className="text-[34px] leading-[1.16] font-bold tracking-tight text-white xl:text-[38px]">
            Ask your company.
            <br />
            Get answers with sources.
          </h1>

          <p className="mt-4 text-[15px] leading-relaxed text-[#b7c7d9]">
            One index across Drive, uploads, and connected tools. Every answer
            links to the exact page.
          </p>

          <ul className="mt-6 space-y-2.5 text-[13.5px] text-[#9cb1c8]">
            {HIGHLIGHTS.map((item) => (
              <li key={item} className="flex items-center gap-2.5">
                <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-[#7ca2c9]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <p className="text-xs text-[#6f86a0]">
          Company Brain · V1 local workspace
        </p>
      </section>

      {/* Right authentication panel */}
      <section className="flex min-h-screen flex-col bg-[#f4f6f9]">
        {/* Mobile header */}
        <header className="flex items-center justify-between bg-[#0c1627] px-5 py-4 lg:hidden">
          <BrandLogo compact />
          <span className="text-[11px] font-medium text-slate-400">
            Northwind Labs
          </span>
        </header>

        <div className="flex flex-1 items-center justify-center px-4 py-8 sm:px-6 lg:px-10">
          <div className="w-full max-w-[400px]">
            <Outlet />
          </div>
        </div>
      </section>
    </main>
  );
}
