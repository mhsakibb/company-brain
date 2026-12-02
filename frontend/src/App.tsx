import {
  ArrowRight,
  BrainCircuit,
  FileSearch,
  ShieldCheck,
  Sparkles,
  Workflow,
} from "lucide-react";

import {
  Link,
  Route,
  Routes,
} from "react-router";

import type { ReactNode } from "react";

function HomePage() {
  return (
    <main className="min-h-screen bg-[#0b1220] text-white">

      <div className="mx-auto flex min-h-screen max-w-7xl flex-col px-6 py-8">

        {/* Header */}
        <header className="flex items-center justify-between">

          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
              <BrainCircuit size={23} />
            </div>

            <span className="text-xl font-semibold tracking-tight">
              Company Brain
            </span>
          </div>

          <span className="rounded-full border border-white/10 px-4 py-2 text-xs text-slate-400">
            PROJECT FOUNDATION
          </span>

        </header>

        {/* Hero */}
        <section className="grid flex-1 items-center gap-12 py-20 lg:grid-cols-2">

          <div>

            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-400/20 bg-blue-400/10 px-4 py-2 text-sm text-blue-300">
              <Sparkles size={15} />
              AI-powered enterprise knowledge
            </div>

            <h1 className="max-w-2xl text-4xl leading-tight font-bold tracking-tight sm:text-5xl lg:text-6xl">
              Your company knowledge.
              <span className="block text-blue-400">
                One intelligent brain.
              </span>
            </h1>

            <p className="mt-6 max-w-xl leading-7 text-slate-400">
              Search documents, retrieve relevant information,
              and generate trustworthy answers with real
              source citations.
            </p>

            <Link
              to="/setup-check"
              className="mt-8 inline-flex items-center gap-3 rounded-xl bg-blue-600 px-6 py-3 font-medium transition hover:bg-blue-500"
            >
              Verify routing
              <ArrowRight size={18} />
            </Link>

          </div>

          {/* Feature preview */}
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-6 shadow-2xl shadow-black/20">

            <div className="mb-6 flex items-center justify-between">
              <span className="font-semibold">
                System foundation
              </span>

              <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400">
                Initializing
              </span>
            </div>

            <div className="space-y-4">

              <Feature
                icon={<FileSearch size={20} />}
                title="Document Intelligence"
                description="Extract and process company documents"
              />

              <Feature
                icon={<BrainCircuit size={20} />}
                title="Retrieval-Augmented Generation"
                description="Find relevant information and generate answers"
              />

              <Feature
                icon={<ShieldCheck size={20} />}
                title="Secure Access"
                description="Keep every user's documents isolated"
              />

              <Feature
                icon={<Workflow size={20} />}
                title="Agentic Workflow"
                description="Connect AI with external tools through MCP"
              />

            </div>

            <div className="mt-8 border-t border-white/10 pt-5">
              <p className="text-xs text-slate-500">
                Building the foundation of Company Brain V1.
              </p>
            </div>

          </div>

        </section>

        <footer className="border-t border-white/10 pt-6 text-sm text-slate-500">
          Company Brain · AI Developer Assessment
        </footer>

      </div>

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
    <div className="flex items-center gap-4 rounded-xl border border-white/5 bg-white/[0.03] p-4">

      <div className="rounded-lg bg-blue-500/10 p-3 text-blue-400">
        {icon}
      </div>

      <div>
        <h3 className="font-medium">{title}</h3>
        <p className="mt-1 text-sm text-slate-400">
          {description}
        </p>
      </div>

    </div>
  );
}

function SetupCheckPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-6 text-white">

      <div className="text-center">

        <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400">
          <ShieldCheck size={32} />
        </div>

        <h1 className="text-3xl font-bold">
          Routing is working!
        </h1>

        <p className="mt-3 text-slate-400">
          Your React application successfully supports navigation.
        </p>

        <Link
          to="/"
          className="mt-7 inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-3 font-medium hover:bg-blue-500"
        >
          Back to home
          <ArrowRight size={17} />
        </Link>

      </div>

    </main>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/setup-check" element={<SetupCheckPage />} />
    </Routes>
  );
}