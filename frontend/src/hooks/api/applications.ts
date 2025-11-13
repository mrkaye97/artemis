import { apiClient } from "common/api/api";

export function useApplications() {
  const createMutation = apiClient.useMutation("post", "/api/applications", {
    retry: 3,
  });

  const deleteMutation = apiClient.useMutation(
    "delete",
    "/api/applications/{posting_id}",
    {
      retry: 3,
    },
  );

  return {
    createMutation,
    deleteMutation,
  };
}
