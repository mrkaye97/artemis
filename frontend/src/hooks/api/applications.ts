import { apiClient } from "common/api/api";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "./postings";

export function useApplications() {
  const queryClient = useQueryClient();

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
    createMutation,
    deleteMutation,
  };
}
