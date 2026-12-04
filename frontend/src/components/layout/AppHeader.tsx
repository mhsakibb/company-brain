import {
  ChevronRight,
  Menu,
  UserRound,
} from "lucide-react";

import { useLocation } from "react-router";

interface AppHeaderProps {
  onMenuClick: () => void;
}

const pageTitles: Record<string, string> = {
  "/app/ask": "Ask",
  "/app/documents": "Documents",
  "/app/upload": "Upload",
  "/app/operations": "Operations",
};

export default function AppHeader({
  onMenuClick,
}: AppHeaderProps) {
  const location = useLocation();

  const currentTitle =
    pageTitles[location.pathname] ?? "Workspace";

  return (
    <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur sm:px-8">

      {/* Left section */}
      <div className="flex items-center gap-3">

        <button
          type="button"
          onClick={onMenuClick}
          aria-label="Open navigation menu"
          className="flex h-10 w-10 items-center justify-center rounded-lg text-slate-600 transition hover:bg-slate-100 lg:hidden"
        >
          <Menu size={21} />
        </button>

        <div>

          <div className="flex items-center gap-2 text-xs text-slate-400">

            <span>Company Brain</span>

            <ChevronRight size={13} />

            <span className="font-medium text-blue-600">
              {currentTitle}
            </span>

          </div>

          <h2 className="mt-1 text-sm font-semibold text-slate-800 sm:text-base">
            {currentTitle}
          </h2>

        </div>

      </div>

      {/* Right section */}
      <div className="flex items-center gap-3">

        <div className="hidden text-right sm:block">

          <p className="text-xs font-semibold text-slate-700">
            Workspace
          </p>

          <p className="mt-0.5 text-[11px] text-slate-400">
            Company Brain
          </p>

        </div>

        <div className="flex h-10 w-10 items-center justify-center rounded-full border border-blue-100 bg-blue-50 text-blue-600">
          <UserRound size={19} />
        </div>

      </div>

    </header>
  );
}