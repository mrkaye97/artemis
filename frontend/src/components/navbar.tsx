import React from "react";
import Image from "next/image";
import { HeroIconOption, HeroIcon } from "components/base/icons";
import PreferencesDrawer from "./preferences/drawer";
import { Button } from "components/ui/button";
import Link from "next/link";
import { usePreferencePopoverStore } from "common/zustand/store";
import { useAuth } from "hooks/auth/auth";

export function Navbar() {
  const { logout } = useAuth();

  const { handleOpenChange: handleOpenChange } = usePreferencePopoverStore();

  return (
    <div className="sticky top-0 z-50 bg-brand-900">
      <div className="flex w-full pb-2 pt-4">
        <div className="w-full rounded-xl border-2 border-brand-600/50 bg-brand-800/95 px-6 py-3 shadow-lg backdrop-blur-sm">
          <div className="flex flex-row items-center justify-between">
            <Link href={"/"} className="flex items-center gap-x-3">
              <div className="relative size-10 overflow-hidden rounded-lg bg-brand-700 p-1.5">
                <Image
                  src="/logo.png"
                  alt="logo"
                  fill
                  style={{
                    objectFit: "contain",
                  }}
                  priority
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
                onClick={() => handleOpenChange(true)}
                className="hover:text-accent-sage hidden text-content-primary md:flex"
              >
                <HeroIcon option={HeroIconOption.CogSixTooth} />
              </Button>
              <PreferencesDrawer />
              <Button
                size="icon"
                variant="ghost"
                onClick={logout}
                className="hover:text-accent-sage hidden text-content-primary md:flex"
              >
                <HeroIcon option={HeroIconOption.ArrowRightStartOnRectangle} />
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
