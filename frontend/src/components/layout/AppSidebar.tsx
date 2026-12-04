import {
  Activity,
  BrainCircuit,
  ChevronRight,
  CloudUpload,
  FileText,
  MessageSquareText,
} from "lucide-react";

import { Link, NavLink } from "react-router";

const navigationItems = [
  {
    label: "Ask",
    description: "AI knowledge assistant",
    path: "/app/ask",
    icon: MessageSquareText,
  },
  {
    label: "Documents",
    description: "Manage your knowledge",
    path: "/app/documents",
    icon: FileText,
  },
  {
    label: "Upload",
    description: "Add new documents",
    path: "/app/upload",
    icon: CloudUpload,
  },
  {
    label: "Operations",
    description: "System analytics",
    path: "/app/operations",
    icon: Activity,
  },
];

interface AppSidebarProps {
  onNavigate?: () => void;
}

export default function AppSidebar({
  onNavigate,
}: AppSidebarProps) {
  return (
    <aside className="flex h-full w-64 flex-col border-r border-slate-200 bg-white">

      {/* Brand */}
      <div className="border-b border-slate-100 px-6 py-6">

        <Link
          to="/app/ask"
          onClick={onNavigate}
          className="flex items-center gap-3"
        >

          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white shadow-lg shadow-blue-600/20">
            <BrainCircuit size={23} />
          </div>

          <div>
            <h1 className="text-base font-bold tracking-tight text-slate-900">
              Company Brain
            </h1>

            <p className="mt-0.5 text-xs text-slate-400">
              Intelligent workspace
            </p>
          </div>

        </Link>

      </div>

      {/* Navigation */}
      <div className="flex-1 px-4 py-7">

        <p className="mb-4 px-3 text-[10px] font-bold tracking-[0.15em] text-slate-400">
          WORKSPACE
        </p>

        <nav className="space-y-2">

          {navigationItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onNavigate}
                className={({ isActive }) =>
                  `group flex items-center gap-3 rounded-xl px-3 py-3 transition-all ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"
                  }`
                }
              >

                {({ isActive }) => (
                  <>

                    <div
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg transition ${
                        isActive
                          ? "bg-blue-600 text-white shadow-sm"
                          : "bg-slate-100 text-slate-500 group-hover:bg-slate-200"
                      }`}
                    >
                      <Icon size={18} />
                    </div>

                    <div className="min-w-0 flex-1">

                      <p className="text-sm font-semibold">
                        {item.label}
                      </p>

                      <p
                        className={`mt-0.5 truncate text-[11px] ${
                          isActive
                            ? "text-blue-500"
                            : "text-slate-400"
                        }`}
                      >
                        {item.description}
                      </p>

                    </div>

                    {isActive && (
                      <ChevronRight
                        size={16}
                        className="shrink-0 text-blue-500"
                      />
                    )}

                  </>
                )}

              </NavLink>
            );
          })}

        </nav>

      </div>

      {/* Sidebar footer */}
      <div className="border-t border-slate-100 p-4">

        <div className="rounded-xl border border-blue-100 bg-blue-50/70 p-4">

          <div className="flex items-center gap-2 text-blue-700">
            <BrainCircuit size={17} />
            <span className="text-xs font-bold">
              Knowledge workspace
            </span>
          </div>

          <p className="mt-2 text-xs leading-5 text-slate-500">
            Your documents, knowledge and insights in one place.
          </p>

        </div>

        <p className="mt-4 text-center text-[10px] text-slate-400">
          Company Brain · V1
        </p>

      </div>

    </aside>
  );
}