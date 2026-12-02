import {
  BrainCircuit,
  FileSearch,
  LockKeyhole,
  ShieldCheck,
} from "lucide-react";

import { Outlet } from "react-router";

import type { ReactNode } from "react";

export default function AuthLayout() {
  return (
    <main className="min-h-screen bg-[#f8fafc] lg:grid lg:grid-cols-2">

      {/* Left branding panel */}
      <section className="relative hidden overflow-hidden bg-[#0b1220] text-white lg:flex">

        <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-blue-600/20 blur-3xl" />

        <div className="absolute -bottom-40 -left-32 h-96 w-96 rounded-full bg-indigo-500/10 blur-3xl" />

        <div className="relative z-10 flex w-full flex-col p-12 xl:p-16">

          {/* Brand */}
          <div className="flex items-center gap-3">

            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600">
              <BrainCircuit size={25} />
            </div>

            <span className="text-xl font-semibold tracking-tight">
              Company Brain
            </span>

          </div>

          {/* Main content */}
          <div className="my-auto max-w-xl">

            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-400/20 bg-blue-400/10 px-4 py-2 text-sm text-blue-300">
              <span className="h-2 w-2 rounded-full bg-blue-400" />
              Intelligent enterprise knowledge
            </div>

            <h1 className="text-4xl leading-tight font-bold xl:text-5xl">
              Your company knowledge.
              <span className="mt-2 block text-blue-400">
                One intelligent brain.
              </span>
            </h1>

            <p className="mt-6 max-w-lg leading-7 text-slate-400">
              Bring your documents together, find the answers
              you need, and make better decisions with
              AI-powered knowledge retrieval.
            </p>

            {/* Features */}
            <div className="mt-10 space-y-6">

              <Feature
                icon={<FileSearch size={20} />}
                title="Find information faster"
                description="Search across your company's knowledge."
              />

              <Feature
                icon={<BrainCircuit size={20} />}
                title="Answers backed by evidence"
                description="Get AI-generated answers with real citations."
              />

              <Feature
                icon={<ShieldCheck size={20} />}
                title="Your knowledge stays protected"
                description="Access is controlled by user permissions."
              />

            </div>

          </div>

          {/* Footer */}
          <div className="flex items-center gap-2 border-t border-white/10 pt-6 text-sm text-slate-500">
            <LockKeyhole size={15} />
            Built for intelligent and secure knowledge access
          </div>

        </div>
      </section>

      {/* Right authentication panel */}
      <section className="flex min-h-screen flex-col">

        {/* Mobile brand */}
        <header className="flex items-center gap-3 p-6 lg:hidden">

          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
            <BrainCircuit size={23} />
          </div>

          <span className="text-lg font-semibold text-slate-900">
            Company Brain
          </span>

        </header>

        <div className="flex flex-1 items-center justify-center px-6 py-10 sm:px-10">

          <div className="w-full max-w-[440px]">
            <Outlet />
          </div>

        </div>

        <footer className="px-6 pb-6 text-center text-xs text-slate-400">
          © 2026 Company Brain. All rights reserved.
        </footer>

      </section>

    </main>
  );
}

function Feature({
  icon,
  title,
  description,
}: {
  icon: ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="flex items-center gap-4">

      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-blue-400">
        {icon}
      </div>

      <div>
        <h3 className="font-medium text-white">
          {title}
        </h3>

        <p className="mt-1 text-sm text-slate-400">
          {description}
        </p>
      </div>

    </div>
  );
}