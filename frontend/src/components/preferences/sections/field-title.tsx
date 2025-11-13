import { useJobTitles, useTitlePreferences } from "hooks/api/preferences";
import { useMemo, useState } from "react";
import { Separator } from "components/ui/separator";
import {
  PreferenceContainer,
  PreferenceSelectorToggle,
  PreferenceSkeleton,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { useAuth } from "hooks/auth/auth";

export function FieldAndTitlePreferences({}) {
  const { createAuthHeader } = useAuth();

  const { data: _titles, isLoading: isTitlesLoading } = useJobTitles();

  const {
    data: _titlePreferences,
    isLoading: isTitlePreferencesLoading,
    createMutation: createTitlePreference,
    deleteMutation: deleteTitlePreference,
  } = useTitlePreferences();

  const isLoading = isTitlesLoading || isTitlePreferencesLoading;
  const titlePreferences = _titlePreferences ?? [];

  const selectedTitles = titlePreferences.map((t) => t.job_title_id);
  const [selectedFields] = useState<string[]>([]);

  const titles = useMemo(
    () =>
      (_titles ?? [])
        .filter((t) => selectedFields.includes(t.job_field_id))
        .sort((a, b) => a.name.localeCompare(b.name)),
    [selectedFields, _titles],
  );

  if (isLoading) {
    return <PreferenceSkeleton n={4} sectionTitle="Field" />;
  }

  return (
    <div className="container flex flex-col gap-y-4 p-0">
      {titles.length > 0 && (
        <>
          <Separator orientation="horizontal" />
          <PreferenceContainer sectionTitle="Title">
            <ToggleSelectorContainer>
              {titles.map((t) => (
                <PreferenceSelectorToggle
                  key={t.id}
                  label={t.name}
                  pressed={selectedTitles.includes(t.id)}
                  handleChange={async (isSelected) => {
                    if (isSelected) {
                      createTitlePreference.mutate({
                        body: {
                          job_title_id: t.id,
                        },
                        headers: createAuthHeader(),
                      });
                    } else {
                      await deleteTitlePreference.mutateAsync({
                        params: {
                          path: {
                            job_title_id: t.id,
                          },
                        },
                        headers: createAuthHeader(),
                      });
                    }
                  }}
                />
              ))}
            </ToggleSelectorContainer>
          </PreferenceContainer>
        </>
      )}
    </div>
  );
}
