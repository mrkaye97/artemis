import { Settings, LogOut } from "lucide-react";
import PreferencesDrawer from "./preferences/drawer";
import { Button } from "components/ui/button";
import { Link } from "@tanstack/react-router";
import { useAuth } from "hooks/auth/auth";
import { usePreferencesDrawer } from "components/layouts/layout";

export function Navbar() {
  const { logout } = useAuth();
  const { isOpen: isPreferencesOpen, setIsOpen: setIsPreferencesOpen } =
    usePreferencesDrawer();

  return (
    <div className="sticky top-0 z-50 bg-brand-900">
      <div className="flex w-full pt-4">
        <div className="w-full rounded-xl border-2 border-brand-600/50 bg-brand-800/95 px-6 py-2 shadow-lg backdrop-blur-sm">
          <div className="flex flex-row items-center justify-between">
            <Link to="/" className="flex items-center gap-x-3">
              <div className="relative size-10 overflow-hidden rounded-lg bg-brand-700 p-1.5">
                <img
                  src="/logo.png"
                  alt="logo"
                  className="h-full w-full object-contain"
                />
              </div>
              <span className="artemis-h4 font-semibold text-white">
                Artemis
              </span>
            </Link>
            <div className="flex flex-row items-center">
              <Button
                size="icon"
                variant="ghost"
                onClick={() => setIsPreferencesOpen(true)}
                className="hidden text-content-primary hover:cursor-pointer hover:text-accent-sage md:flex"
              >
                <Settings className="size-6 hover:cursor-pointer" />
              </Button>
              <PreferencesDrawer
                isOpen={isPreferencesOpen}
                setIsOpen={setIsPreferencesOpen}
              />
              <Button
                size="icon"
                variant="ghost"
                onClick={logout}
                className="hidden text-content-primary hover:cursor-pointer hover:text-accent-sage md:flex"
              >
                <LogOut className="size-6 hover:cursor-pointer" />
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
