import {
  useCities,
  useCountries,
  useGeoSubdivisions,
  useLocationPreferences,
} from "hooks/api/preferences";
import { Autocomplete, AutocompleteOption } from "components/ui/autocomplete";
import { useCallback, useMemo } from "react";

import { Check } from "lucide-react";
import { PreferenceContainer } from "components/preferences/shared";
import { useAuth } from "hooks/auth/auth";

export default function LocationPreferences() {
  const { createAuthHeader } = useAuth();
  const { data: _countries } = useCountries();

  const {
    countryQuery,
    countryCreate,
    countryDelete,
    geoSubdivisionQuery,
    geoSubdivisionCreate,
    geoSubdivisionDelete,
    cityQuery,
    cityCreate,
    cityDelete,
  } = useLocationPreferences();

  const selectedCountryId = (countryQuery.data || [undefined])[0]?.country_id;
  const selectedGeoSubdivisionIds = useMemo(
    () => geoSubdivisionQuery.data?.map((p) => p.geo_subdivision_id) || [],
    [geoSubdivisionQuery.data],
  );

  const selectedCityIds = useMemo(
    () => cityQuery.data?.map((p) => p.city_id) || [],
    [cityQuery.data],
  );

  const { data: _geoSubdivisions } = useGeoSubdivisions({
    country_id: selectedCountryId,
  });
  const { data: _cities } = useCities({
    country_id: selectedCountryId,
    geo_subdivision_ids: selectedGeoSubdivisionIds,
  });

  const countries = useMemo(
    () =>
      (_countries || []).sort((a, b) => {
        if (a.name === "United States") return -1;
        if (b.name === "United States") return 1;
        if (a.name === "Canada") return -1;
        if (b.name === "Canada") return 1;
        return a.name.localeCompare(b.name);
      }),
    [_countries],
  );
  const geoSubdivisions = useMemo(
    () => _geoSubdivisions || [],
    [_geoSubdivisions],
  );
  const cities = useMemo(() => _cities || [], [_cities]);

  const selectedGeoSubdivisions = useMemo(
    () =>
      geoSubdivisions
        .filter((g) => selectedGeoSubdivisionIds.includes(g.id))
        .map((g) => ({
          label: g.name,
          value: g.id,
        })),
    [geoSubdivisions, selectedGeoSubdivisionIds],
  );

  const selectedCities = useMemo(
    () =>
      cities
        .filter((c) => selectedCityIds.includes(c.id))
        .map((c) => ({
          label: c.name,
          value: c.id,
        })),
    [cities, selectedCityIds],
  );

  const isLoading =
    countryQuery.isLoading ||
    geoSubdivisionQuery.isLoading ||
    cityQuery.isLoading;

  const handleRenderOption = useCallback(
    (option: AutocompleteOption, selectedIds: string[]) => (
      <div className="container flex flex-row items-center justify-between p-1 hover:bg-surface-brand-100">
        <p className="artemis-body2 p-1">{option.label}</p>
        {selectedIds.includes(option.value) && <Check className="h-4 w-4" />}
      </div>
    ),
    [],
  );

  if (isLoading) {
    return <></>;
  }

  return (
    <PreferenceContainer sectionTitle="Job Location">
      <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
        <Autocomplete
          options={countries
            .map((c) => ({ label: c.name, value: c.id }))
            .sort((a, b) => {
              if (selectedCountryId === a.value) return -1;
              if (selectedCountryId === b.value) return 1;

              return a.label.localeCompare(b.label);
            })}
          selectedOptions={
            selectedCountryId
              ? [
                  {
                    label:
                      countries.find((c) => c.id === selectedCountryId)?.name ||
                      "Unknown Country",
                    value: selectedCountryId,
                  },
                ]
              : []
          }
          dropdownLabel="Country"
          handleRenderOption={(option) =>
            handleRenderOption(
              option,
              selectedCountryId ? [selectedCountryId] : [],
            )
          }
          handleSelect={(option) => {
            countryCreate.mutate({
              body: { country_id: option.value },
              headers: createAuthHeader(),
            });
          }}
          handleUnselect={(option) => {
            countryDelete.mutate({
              params: {
                path: { country_id: option.value },
              },
              headers: createAuthHeader(),
            });
          }}
        />
        <Autocomplete
          options={geoSubdivisions
            .map((g) => ({ label: g.name, value: g.id }))
            .sort((a, b) => {
              if (
                selectedGeoSubdivisionIds.includes(a.value) &&
                selectedGeoSubdivisionIds.includes(b.value)
              ) {
                return a.label.localeCompare(b.label);
              }
              if (selectedGeoSubdivisionIds.includes(a.value)) return -1;
              if (selectedGeoSubdivisionIds.includes(b.value)) return 1;

              return a.label.localeCompare(b.label);
            })}
          selectedOptions={selectedGeoSubdivisions}
          dropdownLabel="State"
          handleRenderOption={(option) =>
            handleRenderOption(option, selectedGeoSubdivisionIds)
          }
          handleSelect={(option) => {
            geoSubdivisionCreate.mutate({
              body: { geo_subdivision_id: option.value },
              headers: createAuthHeader(),
            });
          }}
          handleUnselect={(option) => {
            geoSubdivisionDelete.mutate({
              params: {
                path: { geo_subdivision_id: option.value },
              },
              headers: createAuthHeader(),
            });

            cities
              .filter((c) => c.geo_subdivision_id === option.value)
              .forEach((c) => {
                if (selectedCityIds.includes(c.id)) {
                  cityDelete.mutate({
                    params: {
                      path: { city_id: c.id },
                    },
                    headers: createAuthHeader(),
                  });
                }
              });
          }}
          disabled={!selectedCountryId}
        />
        <Autocomplete
          options={cities
            .map((c) => ({ label: c.name, value: c.id }))
            .sort((a, b) => {
              if (
                selectedCityIds.includes(a.value) &&
                selectedCityIds.includes(b.value)
              ) {
                return a.label.localeCompare(b.label);
              }
              if (selectedCityIds.includes(a.value)) return -1;
              if (selectedCityIds.includes(b.value)) return 1;

              return a.label.localeCompare(b.label);
            })}
          selectedOptions={selectedCities}
          dropdownLabel="City"
          handleRenderOption={(option) =>
            handleRenderOption(option, selectedCityIds)
          }
          handleSelect={(option) => {
            cityCreate.mutate({
              body: { city_id: option.value },
              headers: createAuthHeader(),
            });
          }}
          handleUnselect={(option) => {
            cityDelete.mutate({
              params: {
                path: { city_id: option.value },
              },
              headers: createAuthHeader(),
            });
          }}
          disabled={
            selectedGeoSubdivisionIds.length === 0 || !selectedCountryId
          }
        />
      </div>
    </PreferenceContainer>
  );
}
