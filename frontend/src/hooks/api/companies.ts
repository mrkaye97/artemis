import { apiClient, fetchClient } from "common/api/api";
import { useAuth } from "hooks/auth/auth";

export function lookUpCompanyBySlug({ id }: { id: string }) {
  return fetchClient.GET("/api/companies/{id}", {
    params: {
      path: {
        id,
      },
    },
  });
}

export function useCompany(id: string) {
  const {createAuthHeader} = useAuth();
  return apiClient.useQuery(
    "get",
    "/api/companies/{id}",
    {
      params: {
        path: {
          id,
        }
      },
      headers: createAuthHeader(),
    }
  )
}