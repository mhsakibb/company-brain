import { useState } from "react";

import { ChevronUp, FolderSync, Loader2, LogOut, RefreshCw } from "lucide-react";
import { Link, NavLink, useNavigate } from "react-router";

import BrandLogo from "@/components/common/BrandLogo";
import { useBrain } from "@/context/useBrain";
import { cn } from "@/lib/utils";

const NAVIGATION_ITEMS = [
  { label: "Ask", path: "/app/ask" },
  { label: "Documents", path: "/app/documents" },
  { label: "Upload", path: "/app/upload" },
  { label: "Ops", path: "/app/operations" },
];

interface AppSidebarProps {
  onNavigate?: () => void;
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "CB";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export default function AppSidebar({ onNavigate }: AppSidebarProps) {
  const navigate = useNavigate();
  const {
    currentUser,
    syncStatus,
    isSyncing,
    syncNotice,
    syncSource,
    signOut,
  } = useBrain();

  const [accountMenuOpen, setAccountMenuOpen] = useState(false);

  async function handleSync(source: "fixture" | "drive") {
    await syncSource(source);
    onNavigate?.();
  }

  async function handleSignOut() {
    setAccountMenuOpen(false);
    await signOut();
    onNavigate?.();
    navigate("/login");
  }

  const displayName = currentUser?.name ?? "Workspace User";
  const displayEmail = currentUser?.email ?? "";
  const initials = getInitials(displayName);

  return (
    <aside className="flex h-full w-[228px] flex-col bg-[#0c1627] text-slate-200 select-none">
      {/* Brand */}
      <div className="px-4 pt-5 pb-4">
        <Link to="/app/ask" onClick={onNavigate} className="inline-flex">
          <BrandLogo />
        </Link>
      </div>

      {/* Primary navigation */}
      <nav aria-label="Workspace navigation" className="px-3 pt-1">
        <div className="space-y-1">
          {NAVIGATION_ITEMS.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  "flex items-center rounded-lg px-3 py-2 text-[13.5px] font-medium transition-colors",
                  isActive
                    ? "bg-[#1a2942] text-white"
                    : "text-slate-300/80 hover:bg-white/6 hover:text-white"
                )
              }
            >
              {item.label}
            </NavLink>
          ))}
        </div>

        <div className="my-3.5 border-t border-white/10" />

        <div className="space-y-1">
          <button
            type="button"
            disabled={isSyncing}
            onClick={() => void handleSync("fixture")}
            className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-[13px] font-medium text-slate-300/80 transition-colors hover:bg-white/6 hover:text-white disabled:opacity-50"
          >
            <span>Sync corpus</span>
            {isSyncing ? (
              <Loader2 size={13} className="animate-spin text-slate-400" />
            ) : (
              <RefreshCw size={13} className="text-slate-500" />
            )}
          </button>

          {syncStatus?.drive_connected && (
            <button
              type="button"
              disabled={isSyncing}
              onClick={() => void handleSync("drive")}
              className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-[13px] font-medium text-slate-300/80 transition-colors hover:bg-white/6 hover:text-white disabled:opacity-50"
            >
              <span>Sync Drive</span>
              <FolderSync size={13} className="text-blue-400" />
            </button>
          )}

          {syncNotice && (
            <p className="px-3 pt-1 text-[11px] leading-4 text-emerald-300">
              {syncNotice}
            </p>
          )}
        </div>
      </nav>

      {/* Bottom user profile & sign out */}
      <div className="relative mt-auto border-t border-white/10 p-3">
        {accountMenuOpen && (
          <div className="mb-2 rounded-lg border border-white/10 bg-[#122038] p-2 shadow-xl">
            <p className="truncate px-2 py-1 text-[11px] text-slate-400">
              {displayEmail}
            </p>

            <div className="my-1 border-t border-white/10" />

            <button
              type="button"
              onClick={() => void handleSignOut()}
              className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs font-medium text-rose-300 transition hover:bg-white/6 hover:text-rose-200"
            >
              <LogOut size={13} />
              <span>Sign out</span>
            </button>
          </div>
        )}

        <button
          type="button"
          onClick={() => setAccountMenuOpen((prev) => !prev)}
          aria-expanded={accountMenuOpen}
          className="flex w-full items-center gap-2.5 rounded-lg p-1.5 text-left transition hover:bg-white/6"
        >
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#1f304a] text-xs font-semibold text-white">
            {initials}
          </span>

          <div className="min-w-0 flex-1">
            <p className="truncate text-[13px] font-medium text-white">
              {displayName}
            </p>
            <p className="truncate text-[11px] text-slate-400">
              {currentUser?.auth_provider === "google"
                ? "Google · Northwind Labs"
                : "User · Northwind Labs"}
            </p>
          </div>

          <ChevronUp
            size={14}
            className={cn(
              "shrink-0 text-slate-400 transition-transform",
              accountMenuOpen ? "rotate-180" : ""
            )}
          />
        </button>
      </div>
    </aside>
  );
}
