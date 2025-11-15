import { useEffect, useMemo, useState } from "react";
import {
  PreferenceContainer,
  PreferenceSelectorToggle,
  PreferenceSkeleton,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { addItemToList, removeItemFromList } from "common/array";
import {
  useEmploymentTypePreferences,
  useEmploymentTypes,
} from "hooks/api/preferences";
import { useAuth } from "hooks/auth/auth";

export function EmploymentTypePreferences() {
  const { createAuthHeader } = useAuth();

  const { data: _employmentTypes, isLoading: isEmploymentTypesLoading } =
    useEmploymentTypes();

  const {
    data: _employmentTypePreferences,
    isLoading: isEmploymentTypePreferencesLoading,
    createMutation,
    deleteMutation,
    isFetched: isEmploymentTypeFetched,
  } = useEmploymentTypePreferences();

  const isLoading =
    isEmploymentTypesLoading || isEmploymentTypePreferencesLoading;
  const employmentTypes = (_employmentTypes ?? []).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
  const employmentTypePreferences = useMemo(
    () => _employmentTypePreferences ?? [],
    [_employmentTypePreferences],
  );
  const isFetched = isEmploymentTypeFetched;

  const [selectedEmploymentTypes, setSelectedEmploymentTypes] = useState<
    string[]
  >([]);

  useEffect(() => {
    if (!isFetched) return;
    if (selectedEmploymentTypes.length !== 0) return;

    setSelectedEmploymentTypes(
      employmentTypePreferences.map((we) => we.employment_type_id),
    );
  }, [isFetched, employmentTypePreferences, selectedEmploymentTypes.length]);

  const sectionTitle = "Employment type";

  if (isLoading) {
    return <PreferenceSkeleton n={1} sectionTitle={sectionTitle} />;
  }

  return (
    <PreferenceContainer sectionTitle={sectionTitle}>
      <div className="container flex flex-col justify-center gap-y-6 p-0">
        <ToggleSelectorContainer>
          {employmentTypes.map((we) => (
            <PreferenceSelectorToggle
              key={we.id}
              label={we.name}
              pressed={selectedEmploymentTypes.includes(we.id)}
              handleChange={async (isSelected) => {
                if (isSelected) {
                  setSelectedEmploymentTypes(
                    addItemToList(selectedEmploymentTypes, we.id),
                  );

                  await createMutation.mutateAsync({
                    body: {
                      employment_type_id: we.id,
                    },
                    headers: createAuthHeader(),
                  });
                } else {
                  setSelectedEmploymentTypes(
                    removeItemFromList(selectedEmploymentTypes, we.id),
                  );

                  await deleteMutation.mutateAsync({
                    params: {
                      path: {
                        employment_type_id: we.id,
                      },
                    },
                    headers: createAuthHeader(),
                  });
                }
              }}
            />
          ))}
        </ToggleSelectorContainer>
      </div>
    </PreferenceContainer>
  );
}
