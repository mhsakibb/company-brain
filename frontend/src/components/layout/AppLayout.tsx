import { useState } from "react";

import { Outlet } from "react-router";

import AppSidebar from "./AppSidebar";
import AppHeader from "./AppHeader";

export default function AppLayout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  function closeMobileNav() {
    setMobileNavOpen(false);
  }

  return (
    <div className="min-h-screen bg-[#f7f9fc]">

      {/* Desktop sidebar */}
      <div className="fixed inset-y-0 left-0 z-30 hidden w-64 lg:block">

        <AppSidebar />

      </div>

      {/* Mobile navigation */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">

          {/* Overlay */}
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={closeMobileNav}
            className="absolute inset-0 bg-slate-950/40 backdrop-blur-[2px]"
          />

          {/* Sidebar */}
          <div className="relative z-10 h-full w-64 shadow-2xl">

            <AppSidebar onNavigate={closeMobileNav} />

          </div>

        </div>
      )}

      {/* Main area */}
      <div className="min-h-screen lg:pl-64">

        <AppHeader
          onMenuClick={() => setMobileNavOpen(true)}
        />

        <main className="mx-auto min-h-[calc(100vh-76px)] w-full max-w-[1600px] p-5 sm:p-7 lg:p-9">

          <Outlet />

        </main>

      </div>

    </div>
  );
}