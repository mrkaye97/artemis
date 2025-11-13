import { useUserPreferences } from "hooks/api/preferences";
import { useEffect, useState } from "react";
import { Slider } from "components/ui/slider";
import {
  PreferenceContainer,
  PreferenceSkeleton,
} from "components/preferences/shared";
import { useAuth } from "hooks/auth/auth";

export function YearsOfExperiencePreferences() {
  const { createAuthHeader } = useAuth();
  const {
    data: userPreferences,
    isLoading: isUserLoading,
    updatePreferencesMutation,
    isFetched,
  } = useUserPreferences();

  const [values, setValues] = useState<number[] | null>([0, 10]);

  const isLoading = isUserLoading || !values;

  useEffect(() => {
    if (!isFetched) return;

    setValues([
      userPreferences?.preferences__minimum_years_of_experience ?? 0,
      userPreferences?.preferences__maximum_years_of_experience ?? 10,
    ]);
  }, [isFetched, userPreferences]);

  if (isLoading) {
    return <PreferenceSkeleton n={1} sectionTitle="Years of experience" />;
  }

  return (
    <PreferenceContainer sectionTitle="Years of experience">
      <div className="container m-0 flex w-full flex-col justify-center gap-y-6 p-0 md:w-[440px]">
        <Slider
          className="md:w-[440px]"
          minStepsBetweenThumbs={0}
          max={10}
          min={0}
          step={1}
          value={values[1] < 10 ? values : [values[0], 10]}
          onValueChange={async (newValues: number[]) => {
            const lowerBound = newValues[0];
            const upperBound = newValues[1] >= 10 ? 100 : newValues[1];

            setValues(newValues);

            await updatePreferencesMutation.mutateAsync({
              body: {
                preferences__minimum_years_of_experience: lowerBound,
                preferences__maximum_years_of_experience: upperBound,
              },
              headers: createAuthHeader(),
            });
          }}
          formatLabel={(value) => {
            if (value >= 10) {
              return "10+";
            }

            return value.toString();
          }}
        />{" "}
      </div>
    </PreferenceContainer>
  );
}
