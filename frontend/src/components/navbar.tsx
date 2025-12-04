import { Settings, LogOut, LogIn, ClipboardList } from "lucide-react";
import PreferencesDrawer from "./preferences/drawer";
import { Button } from "components/ui/button";
import { Link } from "@tanstack/react-router";
import { useAuth } from "hooks/auth/auth";
import { usePreferencesDrawer } from "components/layouts/layout";
import { SiGithub } from "@icons-pack/react-simple-icons";

export function Navbar() {
  const { logout, isAuthenticated } = useAuth();
  const { isOpen: isPreferencesOpen, setIsOpen: setIsPreferencesOpen } =
    usePreferencesDrawer();

  return (
    <div className="sticky top-0 z-50 flex items-center justify-between border-b border-brand-600/30 bg-brand-900/95 px-4 py-2 backdrop-blur-sm">
      <Link to="/" className="flex items-center gap-x-2">
        <div className="relative size-6 overflow-hidden rounded bg-brand-700 p-0.5">
          <img
            src="/logo.png"
            alt="Artemis logo"
            className="h-full w-full object-contain"
          />
        </div>
        <span className="text-sm font-semibold text-white">Artemis</span>
      </Link>
      <div className="flex items-center gap-x-1">
        <PreferencesDrawer
          isOpen={isPreferencesOpen}
          setIsOpen={setIsPreferencesOpen}
        />
        <a
          href="https://github.com/mrkaye97/artemis"
          target="_blank"
          rel="noopener noreferrer"
          aria-label="View on GitHub"
        >
          <Button
            size="icon"
            variant="ghost"
            className="size-8 text-content-primary hover:text-accent-sage"
          >
            <SiGithub className="size-4" />
          </Button>
        </a>
        <Button
          size="icon"
          variant="ghost"
          onClick={() => setIsPreferencesOpen(true)}
          className="size-8 text-content-primary hover:text-accent-sage"
          aria-label="Open preferences"
        >
          <Settings className="size-4" />
        </Button>
        <Link to="/applications">
          <Button
            size="icon"
            variant="ghost"
            className="size-8 text-content-primary hover:text-accent-sage"
            aria-label="Applications"
          >
            <ClipboardList className="size-4" />
          </Button>
        </Link>
        {isAuthenticated ? (
          <Button
            size="icon"
            variant="ghost"
            onClick={logout}
            className="size-8 text-content-primary hover:text-accent-sage"
            aria-label="Log out"
          >
            <LogOut className="size-4" />
          </Button>
        ) : (
          <Link to="/login">
            <Button
              size="icon"
              variant="ghost"
              className="size-8 text-content-primary hover:text-accent-sage"
              aria-label="Log In"
            >
              <LogIn className="size-4" />
            </Button>
          </Link>
        )}
      </div>
    </div>
  );
}
