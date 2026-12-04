import { useState } from "react";

import { Check, ChevronUp, LogOut, RotateCcw, Users } from "lucide-react";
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

export default function AppSidebar({ onNavigate }: AppSidebarProps) {
  const navigate = useNavigate();
  const {
    currentUser,
    users,
    resetDemo,
    resetNotice,
    signOut,
    switchUser,
  } = useBrain();

  const [accountMenuOpen, setAccountMenuOpen] = useState(false);

  function handleResetDemo() {
    resetDemo();
    onNavigate?.();
  }

  function handleSwitchUser(userId: string) {
    switchUser(userId);
    setAccountMenuOpen(false);
    onNavigate?.();
  }

  function handleSignOut() {
    setAccountMenuOpen(false);
    signOut();
    onNavigate?.();
    navigate("/login");
  }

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

        <button
          type="button"
          onClick={handleResetDemo}
          className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-[13.5px] font-medium text-slate-300/80 transition-colors hover:bg-white/6 hover:text-white"
        >
          <span>Reset demo</span>
          {resetNotice ? (
            <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
              <Check size={12} />
              Reset
            </span>
          ) : (
            <RotateCcw size={13} className="text-slate-500" />
          )}
        </button>
      </nav>

      {/* Bottom user profile & ACL switcher */}
      <div className="relative mt-auto border-t border-white/10 p-3">
        {accountMenuOpen && (
          <div className="mb-2 rounded-lg border border-white/10 bg-[#122038] p-2 shadow-xl">
            <div className="flex items-center gap-1.5 px-2 py-1 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              <Users size={11} />
              <span>Switch account (ACL test)</span>
            </div>

            <div className="mt-1 space-y-0.5">
              {users.map((user) => {
                const isActive = user.id === currentUser.id;
                return (
                  <button
                    key={user.id}
                    type="button"
                    onClick={() => handleSwitchUser(user.id)}
                    className={cn(
                      "flex w-full items-center justify-between rounded-md px-2 py-1.5 text-left text-xs transition",
                      isActive
                        ? "bg-[#1f3354] text-white"
                        : "text-slate-300 hover:bg-white/6 hover:text-white"
                    )}
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium">{user.name}</p>
                      <p className="truncate text-[10px] text-slate-400">
                        {user.email}
                      </p>
                    </div>
                    {isActive && (
                      <Check size={13} className="shrink-0 text-emerald-400" />
                    )}
                  </button>
                );
              })}
            </div>

            <div className="my-1.5 border-t border-white/10" />

            <button
              type="button"
              onClick={handleSignOut}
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
            {currentUser.initials}
          </span>

          <div className="min-w-0 flex-1">
            <p className="truncate text-[13px] font-medium text-white">
              {currentUser.name}
            </p>
            <p className="truncate text-[11px] text-slate-400">
              {currentUser.roleLabel}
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
