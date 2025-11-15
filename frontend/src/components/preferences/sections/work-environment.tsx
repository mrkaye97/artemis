import {
  useWorkEnvironmentPreferences,
  useWorkEnvironments,
} from "hooks/api/preferences";
import { useEffect, useMemo, useState } from "react";
import {
  PreferenceContainer,
  PreferenceSelectorToggle,
  PreferenceSkeleton,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { addItemToList, removeItemFromList } from "common/array";
import { useAuth } from "hooks/auth/auth";

export function WorkEnvironmentPreferences() {
  const { createAuthHeader } = useAuth();

  const { data: _workEnvironments, isLoading: isWorkEnvironmentsLoading } =
    useWorkEnvironments();

  const {
    data: _workEnvironmentPreferences,
    isLoading: isWorkEnvironmentPreferencesLoading,
    createMutation,
    deleteMutation,
    isFetched: isWorkEnvironmentFetched,
  } = useWorkEnvironmentPreferences();

  const isLoading =
    isWorkEnvironmentsLoading || isWorkEnvironmentPreferencesLoading;
  const workEnvironments = (_workEnvironments ?? []).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
  const workEnvironmentPreferences = useMemo(
    () => _workEnvironmentPreferences ?? [],
    [_workEnvironmentPreferences],
  );
  const isFetched = isWorkEnvironmentFetched;

  const [selectedWorkEnvironments, setSelectedWorkEnvironments] = useState<
    string[]
  >([]);

  useEffect(() => {
    if (!isFetched) return;
    if (selectedWorkEnvironments.length !== 0) return;

    setSelectedWorkEnvironments(
      workEnvironmentPreferences.map((we) => we.work_environment_id),
    );
  }, [isFetched, workEnvironmentPreferences, selectedWorkEnvironments.length]);

  const sectionTitle = "Work environment";

  if (isLoading) {
    return <PreferenceSkeleton n={1} sectionTitle={sectionTitle} />;
  }

  return (
    <PreferenceContainer sectionTitle={sectionTitle}>
      <div className="container flex flex-col justify-center gap-y-6 p-0">
        <ToggleSelectorContainer>
          {workEnvironments.map((we) => (
            <PreferenceSelectorToggle
              key={we.id}
              label={we.name}
              pressed={selectedWorkEnvironments.includes(we.id)}
              handleChange={async (isSelected) => {
                if (isSelected) {
                  setSelectedWorkEnvironments(
                    addItemToList(selectedWorkEnvironments, we.id),
                  );

                  await createMutation.mutateAsync({
                    body: {
                      work_environment_id: we.id,
                    },
                    headers: createAuthHeader(),
                  });
                } else {
                  setSelectedWorkEnvironments(
                    removeItemFromList(selectedWorkEnvironments, we.id),
                  );

                  await deleteMutation.mutateAsync({
                    params: {
                      path: {
                        work_environment_id: we.id,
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
