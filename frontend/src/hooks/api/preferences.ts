import { useQueryClient } from "@tanstack/react-query";
import { apiClient } from "common/api/api";
import { components, paths } from "types/schema";
import { useAuth } from "hooks/auth/auth";

const userPreferencesEndpoint = "/api/preferences/user";

export const useUserPreferences = () => {
  const queryClient = useQueryClient();
  const { createAuthHeader, isAuthenticated } = useAuth();

  const userPreferencesQuery = apiClient.useQuery(
    "get",
    userPreferencesEndpoint,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      queryKey: ["get", userPreferencesEndpoint],
      enabled: isAuthenticated,
    },
  );

  const updatePreferencesMutation = apiClient.useMutation(
    "patch",
    "/api/preferences/user",
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: ["get", userPreferencesEndpoint],
        });
      },
    },
  );

  return { ...userPreferencesQuery, updatePreferencesMutation };
};

export const useWorkEnvironments = () => {
  const { isAuthenticated, isLoading } = useAuth();
  return apiClient.useQuery(
    "get",
    "/api/work-environments",
    {},
    {
      retry: 3,
      enabled: !isLoading && isAuthenticated,
    },
  );
};

export const useWorkEnvironmentPreferences = () => {
  const { createAuthHeader, isAuthenticated, isLoading } = useAuth();
  const queryClient = useQueryClient();
  const workEnvironmentRoute = "/api/preferences/work-environment";

  console.log("isAuthenticated", isAuthenticated, "isLoading", isLoading);
  const workEnvironmentPreferencesQuery = apiClient.useQuery(
    "get",
    workEnvironmentRoute,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      queryKey: ["get", workEnvironmentRoute],
      enabled: !isLoading && isAuthenticated,
    },
  );

  const createMutation = apiClient.useMutation("post", workEnvironmentRoute, {
    onSettled: async () => {
      return await queryClient.invalidateQueries({
        queryKey: ["get", workEnvironmentRoute],
      });
    },
  });

  const deleteMutation = apiClient.useMutation(
    "delete",
    "/api/preferences/work-environment/{work_environment_id}",
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: ["get", "/api/preferences/work_environment"],
        });
      },
    },
  );

  return {
    ...workEnvironmentPreferencesQuery,
    createMutation,
    deleteMutation,
  };
};

export const useEmploymentTypePreferences = () => {
  const { createAuthHeader, isAuthenticated } = useAuth();
  const queryClient = useQueryClient();
  const employmentTypeRoute = "/api/preferences/employment-type";

  const userEmploymentTypePreferencesQuery = apiClient.useQuery(
    "get",
    employmentTypeRoute,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      queryKey: ["get", employmentTypeRoute],
      enabled: isAuthenticated,
    },
  );

  const createMutation = apiClient.useMutation("post", employmentTypeRoute, {
    onSettled: async () => {
      return await queryClient.invalidateQueries({
        queryKey: ["get", employmentTypeRoute],
      });
    },
  });

  const deleteMutation = apiClient.useMutation(
    "delete",
    "/api/preferences/employment-type/{employment_type_id}",
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: ["get", "/api/preferences/employment_type"],
        });
      },
    },
  );

  return {
    ...userEmploymentTypePreferencesQuery,
    createMutation,
    deleteMutation,
  };
};

export const useJobFields = () => {
  return apiClient.useQuery("get", "/api/fields", {}, { retry: 3 });
};

export const useEmploymentTypes = () => {
  return apiClient.useQuery("get", "/api/employment-types", {}, { retry: 3 });
};

export const useJobTitles = () => {
  return apiClient.useQuery("get", "/api/titles", {}, { retry: 3 });
};

type GetCompaniesParams = NonNullable<
  paths["/api/companies"]["get"]["parameters"]["query"]
>;
export function useCompanies({ skip, limit, search }: GetCompaniesParams) {
  const {createAuthHeader, isLoading, isAuthenticated} = useAuth();
  return apiClient.useQuery(
    "get",
    "/api/companies",
    {
      params: {
        query: {
          skip,
          limit,
          search,
        },
      },
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      queryKey: ["get", "/api/companies", { skip, limit, search }],
      enabled: !isLoading && isAuthenticated,
    },
  );
}

type TemporaryCompanyPreference = {
  user_id: string | null | undefined;
  company_id: string;
  id: number | null;
};

export function useCompanyPreferences() {
  const queryClient = useQueryClient();
  const { userId, createAuthHeader, isAuthenticated, isLoading } = useAuth();
  const companiesRoute = "/api/preferences/company";
  const companyPreferenceQueryKey = "get_company_preferences";

  const userCompanyPreferencesQuery = apiClient.useQuery(
    "get",
    companiesRoute,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      enabled: isAuthenticated && !isLoading,
      queryKey: [companyPreferenceQueryKey],
    },
  );

  const createMutation = apiClient.useMutation("post", companiesRoute, {
    onSettled: async () => {
      return await queryClient.invalidateQueries({
        queryKey: [companyPreferenceQueryKey],
      });
    },
    onMutate: async (toCreate) => {
      const temporaryPreference: TemporaryCompanyPreference = {
        user_id: userId,
        company_id: toCreate.body.company_id,
        id: null,
      };

      await queryClient.cancelQueries({
        queryKey: [companyPreferenceQueryKey],
      });

      const previousCompanyPreferences = queryClient.getQueryData([
        companyPreferenceQueryKey,
      ]) as TemporaryCompanyPreference[];

      queryClient.setQueryData(
        [companyPreferenceQueryKey],
        (old: TemporaryCompanyPreference[]) => [...old, temporaryPreference],
      );

      return { previousCompanyPreferences };
    },
  });

  const deleteMutation = apiClient.useMutation("delete", companiesRoute, {
    onSettled: async () => {
      return await queryClient.invalidateQueries({
        queryKey: [companyPreferenceQueryKey],
      });
    },
    onMutate: async (toDelete) => {
      const temporaryPreference: TemporaryCompanyPreference = {
        user_id: userId,
        company_id: toDelete.params.query.company_id,
        id: null,
      };

      await queryClient.cancelQueries({
        queryKey: [companyPreferenceQueryKey],
      });

      const previousCompanyPreferences = queryClient.getQueryData([
        companyPreferenceQueryKey,
      ]) as TemporaryCompanyPreference[];

      queryClient.setQueryData(
        [companyPreferenceQueryKey],
        (old: TemporaryCompanyPreference[]) =>
          old.filter((c) => c.company_id !== temporaryPreference.company_id),
      );

      return { previousCompanyPreferences };
    },
  });

  return {
    ...userCompanyPreferencesQuery,
    createMutation,
    deleteMutation,
  };
}

type GetCitiesBody =
  paths["/api/cities"]["post"]["requestBody"]["content"]["application/json"];
const useCitiesQueryKeyBase = "get_cities";

export function useCities({ country_id, geo_subdivision_ids }: GetCitiesBody) {
  return apiClient.useQuery(
    "post",
    "/api/cities",
    {
      body: {
        country_id,
        geo_subdivision_ids,
      },
    },
    {
      retry: 3,
      queryKey: [useCitiesQueryKeyBase, { country_id, geo_subdivision_ids }],
      enabled: !!country_id && !!geo_subdivision_ids,
    },
  );
}

export function useCountries() {
  return apiClient.useQuery("get", "/api/countries", {}, { retry: 3 });
}

type GetGeoSubdivisionsParams =
  paths["/api/subdivisions"]["get"]["parameters"]["query"];

const useGeoSubdivisionsQueryKeyBase = "get_geo_subdivisions";

export function useGeoSubdivisions(params: GetGeoSubdivisionsParams) {
  const {isLoading} = useAuth();
  const countryId = params?.country_id;

  return apiClient.useQuery(
    "get",
    "/api/subdivisions",
    {
      params: {
        query: {
          country_id: countryId,
        },
      },
    },
    {
      retry: 3,
      queryKey: [useGeoSubdivisionsQueryKeyBase, { countryId }],
      enabled: !!countryId && !isLoading,
    },
  );
}

type TemporaryCountryPreference = {
  user_id: string | null | undefined;
  country_id: string;
  id: number | null;
};

type TemporaryGeoSubdivisionPreference = {
  user_id: string | null | undefined;
  geo_subdivision_id: string;
  id: number | null;
};

type TemporaryCityPreference = {
  user_id: string | null | undefined;
  city_id: string;
  id: number | null;
};

export function useLocationPreferences() {
  const queryClient = useQueryClient();
  const { userId, createAuthHeader, isAuthenticated } = useAuth();

  const countryQueryKey = "get_country_preferences";
  const geoSubdivisionQueryKey = "get_geo_subdivision_preferences";
  const cityQueryKey = "get_city_preferences";

  const countryQuery = apiClient.useQuery(
    "get",
    "/api/preferences/country",
    {
      headers: createAuthHeader(),
    },
    { retry: 3, enabled: isAuthenticated, queryKey: [countryQueryKey], },
  );

  const geoSubdivisionQuery = apiClient.useQuery(
    "get",
    "/api/preferences/subdivision",
    {
      headers: createAuthHeader(),
    },
    { retry: 3, enabled: isAuthenticated, queryKey: [geoSubdivisionQueryKey] },
  );

  const cityQuery = apiClient.useQuery(
    "get",
    "/api/preferences/city",
    {
      headers: createAuthHeader(),
    },
    { retry: 3, enabled: isAuthenticated, queryKey: [cityQueryKey] },
  );

  const countryCreate = apiClient.useMutation(
    "post",
    "/api/preferences/country",
    {
      onSettled: () => {
        queryClient.invalidateQueries({
          queryKey: [countryQueryKey],
        });
        queryClient.invalidateQueries({
          queryKey: [geoSubdivisionQueryKey],
        });
        queryClient.invalidateQueries({
          queryKey: [cityQueryKey],
        });
      },
      onMutate: async (newCountry) => {
        const temporaryPreference: TemporaryCountryPreference = {
          user_id: userId,
          country_id: newCountry.body.country_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [countryQueryKey],
        });

        const previousCountries = queryClient.getQueryData([
          countryQueryKey,
        ]) as TemporaryCountryPreference[];

        queryClient.setQueryData(
          [countryQueryKey],
          (old: TemporaryCountryPreference[]) => {
            return [...old, temporaryPreference];
          },
        );
        queryClient.setQueryData([geoSubdivisionQueryKey], () => []);
        queryClient.setQueryData([cityQueryKey], () => []);

        return { previousCountries };
      },
    },
  );

  const countryDelete = apiClient.useMutation(
    "delete",
    "/api/preferences/country/{country_id}",
    {
      onSettled: () => {
        queryClient.invalidateQueries({
          queryKey: [countryQueryKey],
        });
        queryClient.invalidateQueries({
          queryKey: [geoSubdivisionQueryKey],
        });
        queryClient.invalidateQueries({
          queryKey: [cityQueryKey],
        });
      },
      onMutate: async (deletedCountry) => {
        const temporaryPreference: TemporaryCountryPreference = {
          user_id: userId,
          country_id: deletedCountry.params.path.country_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [countryQueryKey, geoSubdivisionQueryKey, cityQueryKey],
        });

        const previousCountries = queryClient.getQueryData([
          countryQueryKey,
        ]) as TemporaryCountryPreference[];

        queryClient.setQueryData(
          [countryQueryKey],
          (old: TemporaryCountryPreference[]) => {
            return old.filter(
              (c) => c.country_id !== temporaryPreference.country_id,
            );
          },
        );
        queryClient.setQueryData([geoSubdivisionQueryKey], () => []);
        queryClient.setQueryData([cityQueryKey], () => []);

        return { previousCountries };
      },
    },
  );

  const geoSubdivisionCreate = apiClient.useMutation(
    "post",
    "/api/preferences/subdivision",
    {
      onSettled: () => {
        queryClient.invalidateQueries({
          queryKey: [geoSubdivisionQueryKey],
        });
      },
      onMutate: async (newGeoSubdivision) => {
        const temporaryPreference: TemporaryGeoSubdivisionPreference = {
          user_id: userId,
          geo_subdivision_id: newGeoSubdivision.body.geo_subdivision_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [geoSubdivisionQueryKey, cityQueryKey],
        });

        const previousGeoSubdivisions = queryClient.getQueryData([
          geoSubdivisionQueryKey,
        ]) as TemporaryGeoSubdivisionPreference[];

        queryClient.setQueryData(
          [geoSubdivisionQueryKey],
          (old: TemporaryGeoSubdivisionPreference[]) => {
            return [...old, temporaryPreference];
          },
        );

        return { previousGeoSubdivisions };
      },
    },
  );

  const geoSubdivisionDelete = apiClient.useMutation(
    "delete",
    "/api/preferences/subdivision/{geo_subdivision_id}",
    {
      onSettled: () => {
        queryClient.invalidateQueries({
          queryKey: [geoSubdivisionQueryKey],
        });
        queryClient.invalidateQueries({
          queryKey: [cityQueryKey],
        });
      },
      onMutate: async (deletedGeoSubdivision) => {
        const temporaryPreference: TemporaryGeoSubdivisionPreference = {
          user_id: userId,
          geo_subdivision_id:
            deletedGeoSubdivision.params.path.geo_subdivision_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [geoSubdivisionQueryKey, cityQueryKey],
        });

        const previousGeoSubdivisions = queryClient.getQueryData([
          geoSubdivisionQueryKey,
        ]) as TemporaryGeoSubdivisionPreference[];

        queryClient.setQueryData(
          [geoSubdivisionQueryKey],
          (old: TemporaryGeoSubdivisionPreference[]) => {
            return old.filter(
              (c) =>
                c.geo_subdivision_id !== temporaryPreference.geo_subdivision_id,
            );
          },
        );

        return { previousGeoSubdivisions };
      },
    },
  );

  const cityCreate = apiClient.useMutation("post", "/api/preferences/city", {
    onSettled: () => {
      queryClient.invalidateQueries({
        queryKey: [cityQueryKey],
      });
    },
    onMutate: async (newCity) => {
      const temporaryPreference: TemporaryCityPreference = {
        user_id: userId,
        city_id: newCity.body.city_id,
        id: null,
      };

      await queryClient.cancelQueries({
        queryKey: [cityQueryKey],
      });

      const previousCities = queryClient.getQueryData([
        cityQueryKey,
      ]) as TemporaryCityPreference[];

      queryClient.setQueryData(
        [cityQueryKey],
        (old: TemporaryCityPreference[]) => {
          return [...old, temporaryPreference];
        },
      );

      return { previousCities };
    },
  });

  const cityDelete = apiClient.useMutation(
    "delete",
    "/api/preferences/city/{city_id}",
    {
      onSettled: () => {
        queryClient.invalidateQueries({
          queryKey: [cityQueryKey],
        });
      },
      onMutate: async (deletedCity) => {
        const temporaryPreference: TemporaryCityPreference = {
          user_id: userId,
          city_id: deletedCity.params.path.city_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [cityQueryKey],
        });

        const previousCities = queryClient.getQueryData([
          cityQueryKey,
        ]) as TemporaryCityPreference[];

        queryClient.setQueryData(
          [cityQueryKey],
          (old: TemporaryCityPreference[]) => {
            return old.filter((c) => c.city_id !== temporaryPreference.city_id);
          },
        );

        return { previousCities };
      },
    },
  );

  return {
    countryQuery,
    geoSubdivisionQuery,
    cityQuery,
    countryCreate,
    countryDelete,
    geoSubdivisionCreate,
    geoSubdivisionDelete,
    cityCreate,
    cityDelete,
  };
}

type TemporaryKeywordPreference = {
  user_id: string | null | undefined;
  keyword: string;
  id: number | null;
};

export function useKeywordPreferences() {
  const queryClient = useQueryClient();
  const queryKey = "get_keyword_preferences";
  const keywordRoute = "/api/preferences/keywords";
  const { createAuthHeader, isAuthenticated, userId } = useAuth();

  const keywordPreferencesQuery = apiClient.useQuery(
    "get",
    keywordRoute,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      enabled: isAuthenticated,
      queryKey: [queryKey],
    },
  );

  const createKeywordPreferenceMutation = apiClient.useMutation(
    "post",
    keywordRoute,
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: [queryKey],
        });
      },
      onMutate: async (newKeyword) => {
        const temporaryPreference: TemporaryKeywordPreference = {
          user_id: userId,
          keyword: newKeyword.body.keyword,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [queryKey],
        });

        const previousKeywords = queryClient.getQueryData([
          queryKey,
        ]) as TemporaryKeywordPreference[];

        queryClient.setQueryData(
          [queryKey],
          (old: TemporaryKeywordPreference[]) => {
            return [...old, temporaryPreference];
          },
        );

        return { previousKeywords };
      },
    },
  );

  const deleteKeywordPreferenceMutation = apiClient.useMutation(
    "delete",
    keywordRoute,
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: [queryKey],
        });
      },
      onMutate: async (toDelete) => {
        const temporaryPreference: TemporaryKeywordPreference = {
          user_id: userId,
          keyword: toDelete.params.query.keyword,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [queryKey],
        });

        const previousKeywords = queryClient.getQueryData([
          queryKey,
        ]) as TemporaryKeywordPreference[];

        queryClient.setQueryData(
          [queryKey],
          (old: TemporaryKeywordPreference[]) => {
            return old.filter((k) => k.keyword !== temporaryPreference.keyword);
          },
        );

        return { previousKeywords };
      },
    },
  );

  return {
    ...keywordPreferencesQuery,
    createKeywordPreferenceMutation,
    deleteKeywordPreferenceMutation,
  };
}

export type UserPreferenceStatusEnum =
  components["schemas"]["PreferenceFavoriteIgnore"];

export const jobFieldPreferenceQueryKey = ["get_field_preferences"];
export const jobTitlePreferenceQueryKey = ["get_title_preferences"];
export const freeTextJobTitlePreferenceQueryKey = [
  "get_free_text_title_preferences",
];

type TemporaryTitlePreference = {
  user_id: string | null | undefined;
  job_title_id: string;
  id: number | null;
};

export function useTitlePreferences() {
  const queryClient = useQueryClient();
  const { createAuthHeader, isAuthenticated, userId } = useAuth();
  const jobTitleRoute = "/api/preferences/title";

  const query = apiClient.useQuery(
    "get",
    jobTitleRoute,
    {
      headers: createAuthHeader(),
    },
    {
      retry: 3,
      enabled: isAuthenticated,
      queryKey: [jobTitlePreferenceQueryKey],
    },
  );

  const createMutation = apiClient.useMutation("post", jobTitleRoute, {
    onSettled: async () => {
      return await queryClient.invalidateQueries({
        queryKey: [jobTitlePreferenceQueryKey],
      });
    },
    onMutate: async (newTitle) => {
      const temporaryPreference: TemporaryTitlePreference = {
        user_id: userId,
        job_title_id: newTitle.body.job_title_id,
        id: null,
      };

      await queryClient.cancelQueries({
        queryKey: [jobTitlePreferenceQueryKey],
      });

      const previousTitles = queryClient.getQueryData([
        jobTitlePreferenceQueryKey,
      ]) as TemporaryTitlePreference[];

      queryClient.setQueryData(
        [jobTitlePreferenceQueryKey],
        (old: TemporaryTitlePreference[]) => {
          return [...old, temporaryPreference];
        },
      );

      return { previousTitles };
    },
  });

  const deleteMutation = apiClient.useMutation(
    "delete",
    "/api/preferences/title/{job_title_id}",
    {
      onSettled: async () => {
        return await queryClient.invalidateQueries({
          queryKey: ["get", jobTitleRoute],
        });
      },
      onMutate: async (toDelete) => {
        const temporaryPreference: TemporaryTitlePreference = {
          user_id: userId,
          job_title_id: toDelete.params.path.job_title_id,
          id: null,
        };

        await queryClient.cancelQueries({
          queryKey: [jobTitlePreferenceQueryKey],
        });

        const previousTitles = queryClient.getQueryData([
          jobTitlePreferenceQueryKey,
        ]) as TemporaryTitlePreference[];

        queryClient.setQueryData(
          [jobTitlePreferenceQueryKey],
          (old: TemporaryTitlePreference[]) =>
            old.filter(
              (t) => t.job_title_id !== temporaryPreference.job_title_id,
            ),
        );

        return { previousTitles };
      },
    },
  );

  return { ...query, createMutation, deleteMutation };
}
