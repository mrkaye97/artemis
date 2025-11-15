import {
  useJobFields,
  useJobTitles,
  useTitlePreferences,
} from "hooks/api/preferences";
import { useEffect, useMemo, useState } from "react";
import { Separator } from "components/ui/separator";
import {
  PreferenceContainer,
  PreferenceSelectorToggle,
  PreferenceSkeleton,
  ToggleSelectorContainer,
} from "components/preferences/shared";
import { useAuth } from "hooks/auth/auth";

export function FieldAndTitlePreferences() {
  const { createAuthHeader } = useAuth();

  const { data: _titles, isLoading: isTitlesLoading } = useJobTitles();
  const { data: _fields, isLoading: isFieldsLoading } = useJobFields();

  const {
    data: _titlePreferences,
    isLoading: isTitlePreferencesLoading,
    createMutation: createTitlePreference,
    deleteMutation: deleteTitlePreference,
  } = useTitlePreferences();

  const isLoading =
    isTitlesLoading || isTitlePreferencesLoading || isFieldsLoading;
  const titlePreferences = useMemo(
    () => _titlePreferences ?? [],
    [_titlePreferences],
  );
  const fields = (_fields ?? []).sort((a, b) => a.name.localeCompare(b.name));

  const selectedTitles = titlePreferences.map((t) => t.job_title_id);
  const [selectedFields, setSelectedFields] = useState<string[]>([]);

  useEffect(() => {
    const fieldIds = new Set<string>();
    titlePreferences.forEach((tp) => {
      const title = _titles?.find((t) => t.id === tp.job_title_id);
      if (title) {
        fieldIds.add(title.job_field_id);
      }
    });

    setSelectedFields(Array.from(fieldIds));
  }, [titlePreferences, _titles]);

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
      <PreferenceContainer sectionTitle="Field">
        <ToggleSelectorContainer>
          {fields.map((f) => (
            <PreferenceSelectorToggle
              key={f.id}
              label={f.name}
              pressed={selectedFields.includes(f.id)}
              handleChange={async (isSelected) => {
                if (isSelected) {
                  setSelectedFields((prev) => [...prev, f.id]);
                } else {
                  setSelectedFields((prev) => prev.filter((id) => id !== f.id));
                  const titlesToDelete = titles.filter(
                    (t) => t.job_field_id === f.id,
                  );
                  const titlePreferencesToDelete = titlePreferences.filter(
                    (tp) =>
                      titlesToDelete.some((t) => t.id === tp.job_title_id),
                  );

                  for (const tp of titlePreferencesToDelete) {
                    await deleteTitlePreference.mutateAsync({
                      params: {
                        path: {
                          job_title_id: tp.job_title_id,
                        },
                      },
                      headers: createAuthHeader(),
                    });
                  }
                }
              }}
            />
          ))}
        </ToggleSelectorContainer>
      </PreferenceContainer>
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
