import { useCallback, useEffect } from "react";
import { Button } from "components/ui/button";
import { Separator } from "components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "components/ui/tabs";
import { FieldAndTitlePreferences } from "components/preferences/sections/field-title";
import { YearsOfExperiencePreferences } from "components/preferences/sections/years-of-experience";
import { WorkEnvironmentPreferences } from "components/preferences/sections/work-environment";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "hooks/api/postings";
import { EmploymentTypePreferences } from "components/preferences/sections/employment-type";
import { SalaryPreferences } from "components/preferences/sections/salary";
import { Link, useLocation } from "@tanstack/react-router";
import LocationPreferences from "components/preferences/sections/location";
import CompanyPreferences from "components/preferences/sections/company";
import { KeywordPreferences } from "components/preferences/sections/keyword";
import { Drawer, DrawerContent, DrawerTitle } from "components/ui/drawer";

const preferenceTabs = [
  {
    key: "job",
    label: "Job",
  },
  {
    key: "company",
    label: "Company",
  },
  {
    key: "keywords",
    label: "Keywords",
  },
];

function TabContentContainer({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="flex flex-col gap-y-4 overflow-y-auto overflow-x-clip p-6 pb-10"
      style={{
        maxHeight: "calc(100vh - 172px)",
      }}
    >
      {children}
    </div>
  );
}

export default function PreferencesDrawer({
  isOpen,
  setIsOpen,
}: {
  isOpen: boolean;
  setIsOpen: (open: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const { pathname } = useLocation();

  const handleOpenChange = useCallback(
    (_isOpen: boolean) => {
      setIsOpen(_isOpen);

      if (!_isOpen) {
        queryClient.invalidateQueries({
          queryKey: [infinitePostingsQueryKey],
        });
      }
    },
    [setIsOpen, queryClient],
  );

  useEffect(() => {
    const searchParams = new URLSearchParams(window.location.search);

    if (searchParams.get("prefs") === "open") {
      handleOpenChange(true);
      searchParams.delete("prefs");
      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${searchParams.toString()}`,
      );
    }
  }, [handleOpenChange]);

  useEffect(() => {
    handleOpenChange(false);
  }, [pathname, handleOpenChange]);

  return (
    <Drawer open={isOpen} onOpenChange={handleOpenChange} direction="right">
      <DrawerContent className="grid h-screen w-[360px] rounded-l-lg md:w-[640px] lg:w-[800px]">
        <div className="h-[90dvh] w-[360px] md:w-[640px] lg:w-[800px]">
          <Tabs defaultValue="job" className="w-full overflow-auto">
            <div className="sticky top-0 h-[144px] p-6">
              <div className="flex flex-row items-end justify-between">
                <DrawerTitle className="artemis-h4">Preferences</DrawerTitle>
                <div className="hidden flex-col-reverse items-end gap-y-2 md:flex">
                  <Link to="/">
                    <Button
                      onClick={() => {
                        handleOpenChange(false);
                      }}
                    >
                      Show job matches
                    </Button>
                  </Link>
                </div>
              </div>

              <TabsList
                data-vaul-no-drag
                className="mb-4 mt-8 flex w-full flex-row justify-start gap-x-2 overflow-x-auto"
              >
                {preferenceTabs.map((t) => (
                  <TabsTrigger key={t.key} value={t.key} className="px-8">
                    {t.label}
                  </TabsTrigger>
                ))}
              </TabsList>
            </div>
            <TabsContent value="job">
              <TabContentContainer>
                <FieldAndTitlePreferences />{" "}
                <Separator orientation="horizontal" />
                <div data-vaul-no-drag>
                  <YearsOfExperiencePreferences />
                </div>
                <Separator orientation="horizontal" />
                <WorkEnvironmentPreferences />
                <Separator orientation="horizontal" />
                <LocationPreferences />
                <Separator orientation="horizontal" />
                <EmploymentTypePreferences />
                <Separator orientation="horizontal" />
                <SalaryPreferences />
              </TabContentContainer>{" "}
            </TabsContent>
            <TabsContent value="company">
              <TabContentContainer>
                <CompanyPreferences />
              </TabContentContainer>{" "}
            </TabsContent>
            <TabsContent value="keywords">
              <TabContentContainer>
                <KeywordPreferences />
              </TabContentContainer>
            </TabsContent>
          </Tabs>
        </div>
      </DrawerContent>
    </Drawer>
  );
}
