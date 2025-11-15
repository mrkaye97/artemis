import React from "react";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { HeroIconOption, HeroIcon } from "components/base/icons";
import PreferencesDrawer from "./preferences/drawer";
import { Button } from "components/ui/button";
import { Tabs, TabsList } from "components/ui/tabs";
import { TabsTrigger } from "@radix-ui/react-tabs";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "components/ui/dropdown-menu";
import Link from "next/link";
import { usePreferencePopoverStore } from "common/zustand/store";
import { useAuth } from "hooks/auth/auth";

type RenderMenuItemProps = {
  href: string;
  icon: React.ReactNode;
  text: string;
  className?: string;
};

function MenuItem({ href, icon, text, className }: RenderMenuItemProps) {
  return (
    <div className={className}>
      <Link href={href} className="no-underline">
        <DropdownMenuItem className="flex flex-row items-center justify-start gap-x-2 p-2 text-content-primary no-underline">
          {icon}
          <p className="artemis-body1 text-content-primary no-underline">
            {text}
          </p>
        </DropdownMenuItem>
      </Link>
    </div>
  );
}

function MenuContent() {
  const { handleOpenChange: handleOpenChange } = usePreferencePopoverStore();
  const { logout } = useAuth();

  return (
    <>
      {MenuItem({
        href: "/",
        icon: <HeroIcon option={HeroIconOption.Briefcase} />,
        text: "Jobs",
        className: "md:hidden",
      })}
      <DropdownMenuItem
        onClick={() => handleOpenChange(true)}
        className="flex items-center p-2 hover:bg-none md:hidden"
      >
        <p className="artemis-body1 flex items-center">
          <div className="mr-2">
            <HeroIcon option={HeroIconOption.CogSixTooth} />
          </div>
          Preferences
        </p>
      </DropdownMenuItem>
      <DropdownMenuItem
        onClick={logout}
        className="flex items-center p-2 hover:bg-none"
      >
        <p className="artemis-body1 flex items-center">
          <div className="mr-2">
            <HeroIcon option={HeroIconOption.ArrowRightStartOnRectangle} />
          </div>
          Log Out
        </p>
      </DropdownMenuItem>
    </>
  );
}

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();

  const { handleOpenChange: handleOpenChange } = usePreferencePopoverStore();

  return (
    <div className="sticky top-0 z-50 rounded-md bg-brand-900">
      <div className="absolute z-50 flex w-full grow rounded-md pt-4">
        <div className="size-full rounded-2xl border border-brand-700 bg-brand-800 px-6 py-2 shadow-md">
          <div className="flex flex-row items-center justify-between">
            <div className="relative size-[64px] overflow-auto">
              <Link href={"/"}>
                <div className="flex flex-row">
                  <div>
                    <Image
                      src="/logo.png"
                      alt="logo"
                      fill
                      style={{
                        objectFit: "scale-down",
                        borderRadius: "8px",
                      }}
                      priority
                    />
                  </div>
                  <p>Artemis</p>
                </div>
              </Link>
            </div>
            <div className="flex flex-row items-center">
              <div className="hidden md:block">
                <Tabs
                  value={pathname}
                  onValueChange={(path) => {
                    if (path === "preferences") {
                      handleOpenChange(true);
                      return;
                    }

                    router.push(path);
                  }}
                >
                  <TabsList>
                    <TabsTrigger
                      key={"Jobs"}
                      value="/"
                      className="data-[state=active]:border-accent-sage rounded-xl px-1 py-2 data-[state=active]:border data-[state=active]:bg-brand-700"
                    >
                      <p className="artemis-h6 px-4">{"Jobs"}</p>
                    </TabsTrigger>
                    <TabsTrigger
                      key={"Preferences"}
                      value={"preferences"}
                      className="data-[state=active]:border-accent-sage data-[state=active]:border"
                    >
                      <p className="artemis-h6 px-4">{"Preferences"}</p>
                    </TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>
              <PreferencesDrawer />
              <div className="md:hidden">
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="ghost" size="icon">
                      <HeroIcon option={HeroIconOption.EllipsisVertical} />
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent className="mr-2 mt-4 w-56 rounded-md border border-brand-700 bg-brand-800 shadow-lg md:mr-8">
                    <MenuContent />
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
              <Button
                size="icon"
                variant="ghost"
                // todo: logout here
                onClick={() => {}}
                className="hidden md:flex"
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
