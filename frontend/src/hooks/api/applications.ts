import { apiClient } from "common/api/api";
import { useAuth } from "../auth/auth";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "./postings";
import { components } from "types/schema";

type ApplicationStatus = components["schemas"]["ApplicationStatus"];
type OrderByColumn = "created_at" | "updated_at" | "company" | "status";
type OrderByDirection = "asc" | "desc";

export function useApplications(params?: {
  statusFilter?: ApplicationStatus[];
  orderByColumn?: OrderByColumn;
  orderByDirection?: OrderByDirection;
}) {
  const queryClient = useQueryClient();
  const { isAuthenticated, createAuthHeader } = useAuth();

  const applications = apiClient.useQuery(
    "get",
    "/api/applications",
    {
      params: {
        query: {
          order_by_column: params?.orderByColumn,
          order_by_direction: params?.orderByDirection,
        },
      },
      body: params?.statusFilter || null,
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
      await queryClient.invalidateQueries({
        queryKey: ["get", "/api/applications"],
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
        await queryClient.invalidateQueries({
          queryKey: ["get", "/api/applications"],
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
