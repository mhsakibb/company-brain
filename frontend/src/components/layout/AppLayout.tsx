import { useState } from "react";

import { Menu, X } from "lucide-react";
import { Navigate, Outlet } from "react-router";

import BrandLogo from "@/components/common/BrandLogo";
import { useBrain } from "@/context/useBrain";
import AppSidebar from "./AppSidebar";

export default function AppLayout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const { currentUser, isAuthenticated, isAuthLoading } = useBrain();

  if (isAuthLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f5f7fa] text-sm text-slate-500">
        Loading workspace...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  function closeMobileNav() {
    setMobileNavOpen(false);
  }

  const initials = (currentUser?.name ?? "CB")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0] ?? "")
    .join("")
    .toUpperCase();

  return (
    <div className="min-h-screen bg-[#f5f7fa] text-slate-900">
      {/* Desktop persistent sidebar */}
      <div className="fixed inset-y-0 left-0 z-30 hidden lg:block">
        <AppSidebar />
      </div>

      {/* Mobile navigation drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={closeMobileNav}
            className="absolute inset-0 bg-slate-950/50 backdrop-blur-[1px]"
          />

          <div className="relative z-10 flex h-full w-fit shadow-2xl">
            <AppSidebar onNavigate={closeMobileNav} />
            <button
              type="button"
              aria-label="Close sidebar"
              onClick={closeMobileNav}
              className="mt-3 ml-2 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#0c1627]/90 text-white shadow-md"
            >
              <X size={18} />
            </button>
          </div>
        </div>
      )}

      {/* Main workspace area */}
      <div className="min-h-screen lg:pl-[228px]">
        {/* Mobile top bar */}
        <div className="sticky top-0 z-20 flex h-14 items-center justify-between bg-[#0c1627] px-4 text-white lg:hidden">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-200 transition hover:bg-white/10"
            >
              <Menu size={20} />
            </button>
            <BrandLogo compact />
          </div>

          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#1f304a] text-[11px] font-semibold text-white">
            {initials || "CB"}
          </span>
        </div>

        <main className="mx-auto w-full max-w-[1480px] px-4 py-5 sm:px-7 sm:py-6 lg:px-8 lg:py-7">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
