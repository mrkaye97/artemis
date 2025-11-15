import React, { useMemo, useState } from "react";
import {
  FavoriteExcludeAutocompleteOption,
  NoStatuses,
  PreferenceContainer,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import {
  useCompanies,
  useCompanyPreferences,
  UserPreferenceStatusEnum,
} from "hooks/api/preferences";
import { components } from "types/schema";
import { CompanyFavicon } from "components/jobs/postingCard";
import { Link } from "@tanstack/react-router";
import { Popover, PopoverContent, PopoverTrigger } from "components/ui/popover";
import { useDebounce } from "@uidotdev/usehooks";
import { usePreferencePopoverStore } from "common/zustand/store";
import { Button } from "components/ui/button";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandList,
} from "components/ui/command";
import { CommandLoading } from "cmdk";
import { Search } from "lucide-react";
import { Separator } from "components/ui/separator";
import { useAuth } from "hooks/auth/auth";

type Company = Pick<
  components["schemas"]["Company"],
  "id" | "name" | "favicon_external_key"
>;

const CompanyPreferenceAutocompleteOption = React.memo(
  function CompanyPreferenceAutocompleteOption({
    id,
    name,
    status,
    favicon_external_key,
  }: Company & { status: UserPreferenceStatusEnum | null }) {
    const { createAuthHeader } = useAuth();
    const { createMutation, deleteMutation } = useCompanyPreferences();

    return (
      <FavoriteExcludeAutocompleteOption
        show="icons"
        handleStatusChange={(_status, action) => {
          if (!_status) {
            return;
          }

          if (action === "create") {
            createMutation.mutate({
              body: {
                company_id: id,
                status: _status,
              },
              headers: createAuthHeader(),
            });
          } else if (action === "delete") {
            deleteMutation.mutate({
              params: {
                query: {
                  company_id: id,
                },
              },
              headers: createAuthHeader(),
            });
          }
        }}
        status={status}
      >
        <CompanyLinkArea
          id={id}
          name={name}
          favicon_external_key={favicon_external_key}
        />
      </FavoriteExcludeAutocompleteOption>
    );
  },
);

function CompanyLinkArea({ name, id, favicon_external_key }: Company) {
  const { handleOpenChange } = usePreferencePopoverStore();

  return (
    <Link
      to="/companies/$company"
      params={{ company: id }}
      onClick={() => handleOpenChange(false)}
    >
      <div className="flex flex-row items-center justify-start gap-x-2 px-1">
        <CompanyFavicon faviconKey={favicon_external_key} />
        <p>{name}</p>
      </div>
    </Link>
  );
}

export default function CompanyPreferences() {
  const { createAuthHeader } = useAuth();
  const {
    data: _companyPreferences,
    isLoading: isCompanyPreferencesLoading,
    deleteMutation,
  } = useCompanyPreferences();
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 100);

  const {
    data: _companies,
    isLoading: isCompaniesLoading,
    isFetching: isCompaniesFetching,
  } = useCompanies({
    skip: 0,
    limit: 100,
    search: debouncedSearch,
  });

  const companyPreferences = _companyPreferences ?? [];
  const favoriteCompanies = useMemo(
    () =>
      companyPreferences
        .filter((cp) => cp.status === "FAVORITED")
        .sort((a, b) =>
          a.company_name
            .toLowerCase()
            .localeCompare(b.company_name.toLowerCase()),
        ),
    [companyPreferences],
  );
  const excludedCompanies = useMemo(
    () =>
      companyPreferences
        .filter((cp) => cp.status === "EXCLUDED")
        .sort((a, b) =>
          a.company_name
            .toLowerCase()
            .localeCompare(b.company_name.toLowerCase()),
        ),
    [companyPreferences],
  );

  const companies = _companies ?? [];

  const isLoading = isCompaniesLoading || isCompanyPreferencesLoading;
  return (
    <PreferenceContainer sectionTitle="Company">
      <Popover>
        <PopoverTrigger className="md:w-[440px]" asChild>
          <Button
            variant="outlined"
            role="combobox"
            className="artemis-body1 justify-start gap-x-2 text-content-primary"
          >
            <Search className="size-6" />
            Search for a company
          </Button>
        </PopoverTrigger>
        <PopoverContent className="popover-content-width-full overflow-y-auto rounded-xl p-0">
          <Command shouldFilter={false}>
            <CommandInput
              placeholder="Search for a company"
              className="h-9"
              onChangeCapture={(e) => setSearch(e.currentTarget.value)}
            />
            <CommandList>
              {(isLoading || isCompaniesFetching) && (
                <CommandLoading>
                  <></>
                </CommandLoading>
              )}
              {companies.length === 0 && !isLoading && !isCompaniesFetching && (
                <CommandEmpty>No companies found</CommandEmpty>
              )}
              <CommandGroup>
                {companies.map((company, ix) => (
                  <div key={company.id} className="m-0 p-0">
                    {ix > 0 && <Separator orientation="horizontal" />}

                    <CompanyPreferenceAutocompleteOption
                      id={company.id}
                      name={company.name}
                      favicon_external_key={company.favicon_external_key}
                      status={
                        companyPreferences.find(
                          (cp) => cp.company_id === company.id,
                        )?.status ?? null
                      }
                    />
                  </div>
                ))}
              </CommandGroup>
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>
      <div className="container flex flex-col gap-y-2 p-0">
        <div className="flex flex-row items-center justify-start gap-x-4">
          <p className="my-2">Favorites</p>
        </div>

        {favoriteCompanies.length === 0 ? (
          <NoStatuses status={"FAVORITED"} label="companies" />
        ) : (
          <ToggleSelectorContainer>
            {favoriteCompanies.map((companyPreference) => (
              <div
                key={companyPreference.company_name}
                className="rounded-lg border border-brand-500/30 bg-brand-900/20 px-3 py-2 shadow-sm"
              >
                <FavoriteExcludeAutocompleteOption
                  key={companyPreference.company_name}
                  show="delete"
                  handleStatusChange={(_status, action) => {
                    if (!_status) {
                      return;
                    }

                    if (action === "create") {
                      // Do nothing
                    } else if (action === "delete") {
                      deleteMutation.mutate({
                        params: {
                          query: {
                            company_id: companyPreference.company_id,
                          },
                        },
                        headers: createAuthHeader(),
                      });
                    }
                  }}
                  status={"FAVORITED"}
                >
                  <CompanyLinkArea
                    name={companyPreference.company_name}
                    id={companyPreference.company_id}
                    favicon_external_key={
                      companyPreference.favicon_external_key
                    }
                  />
                </FavoriteExcludeAutocompleteOption>
              </div>
            ))}
          </ToggleSelectorContainer>
        )}
      </div>
      <div>
        <p className="my-2">Excluded</p>
        {excludedCompanies.length === 0 ? (
          <NoStatuses status={"EXCLUDED"} label="companies" />
        ) : (
          <ToggleSelectorContainer>
            {excludedCompanies.map((companyPreference) => (
              <div
                key={companyPreference.company_name}
                className="rounded-lg border border-neutralGray-700 bg-neutralGray-800/50 px-3 py-2 shadow-sm"
              >
                <FavoriteExcludeAutocompleteOption
                  key={companyPreference.company_name}
                  show="delete"
                  handleStatusChange={(_status, action) => {
                    if (!_status) {
                      return;
                    }

                    if (action === "create") {
                      // Do nothing
                    } else if (action === "delete") {
                      deleteMutation.mutate({
                        params: {
                          query: {
                            company_id: companyPreference.company_id,
                          },
                        },
                        headers: createAuthHeader(),
                      });
                    }
                  }}
                  status={"EXCLUDED"}
                >
                  <CompanyLinkArea
                    name={companyPreference.company_name}
                    id={companyPreference.company_id}
                    favicon_external_key={
                      companyPreference.favicon_external_key
                    }
                  />
                </FavoriteExcludeAutocompleteOption>
              </div>
            ))}
          </ToggleSelectorContainer>
        )}
      </div>
    </PreferenceContainer>
  );
}
