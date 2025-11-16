import { useUserPreferences } from "hooks/api/preferences";
import { useEffect, useState } from "react";
import {
  PreferenceContainer,
  PreferenceSkeleton,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { Input } from "components/ui/input";
import { debounce } from "lodash";
import { useAuth } from "hooks/auth/auth";

export function SalaryPreferences() {
  const { createAuthHeader } = useAuth();
  const {
    data: userPreferences,
    isLoading: isUserLoading,
    updatePreferencesMutation,
    isFetched,
  } = useUserPreferences();

  const debouncedMutate = debounce((value: number) => {
    updatePreferencesMutation.mutate({
      body: {
        preferences__minimum_salary: value,
      },
      headers: createAuthHeader(),
    });
  }, 300);

  const isLoading = isUserLoading;

  const [minimumSalary, setMinimumSalary] = useState<number | undefined>(
    undefined,
  );

  useEffect(() => {
    if (!isFetched) return;

    setMinimumSalary(userPreferences?.preferences__minimum_salary ?? 0);
  }, [isFetched, userPreferences?.preferences__minimum_salary]);

  if (isLoading) {
    return <PreferenceSkeleton n={1} sectionTitle="Minimum salary" />;
  }

  return (
    <PreferenceContainer sectionTitle="Minimum salary">
      <div className="container m-0 flex flex-col justify-center gap-y-6 rounded-2xl p-0">
        <ToggleSelectorContainer>
          <Input
            type="number"
            className="rounded-2xl px-4 py-6"
            placeholder=""
            value={minimumSalary}
            onChange={(event) => {
              let value;
              if (!event.target.value) {
                value = undefined;
              } else {
                try {
                  value = parseInt(event.target.value);
                } catch {
                  value = undefined;
                }
              }

              setMinimumSalary(value);
              debouncedMutate(value ?? 0);
            }}
            startAdornment="$"
          />
        </ToggleSelectorContainer>
      </div>
    </PreferenceContainer>
  );
}
