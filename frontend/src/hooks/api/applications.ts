import { apiClient } from "common/api/api";
import { useAuth } from "../auth/auth";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "./postings";

export function useApplications() {
  const queryClient = useQueryClient();
  const { isAuthenticated, createAuthHeader } = useAuth();

  const applications = apiClient.useQuery(
    "get",
    "/api/applications",
    {
      params: {
        query: {},
      },
      headers: createAuthHeader(),
    },
    {
      enabled: isAuthenticated,
    },
  );

  const createMutation = apiClient.useMutation("post", "/api/applications", {
    retry: 3,
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: [infinitePostingsQueryKey],
      });
      await queryClient.invalidateQueries({
        queryKey: ["get", "/api/postings/{id}"],
      });
    },
  });

  const deleteMutation = apiClient.useMutation(
    "delete",
    "/api/applications/{posting_id}",
    {
      retry: 3,
      onSuccess: async () => {
        await queryClient.invalidateQueries({
          queryKey: [infinitePostingsQueryKey],
        });
        await queryClient.invalidateQueries({
          queryKey: ["get", "/api/postings/{id}"],
        });
      },
    },
  );

  return {
    applications,
    createMutation,
    deleteMutation,
  };
}
