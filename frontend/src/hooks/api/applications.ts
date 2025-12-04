import { apiClient } from "common/api/api";
import { useAuth } from "../auth/auth";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "./postings";
import { components } from "types/schema";
import { useMemo } from "react";
import { OrderByColumn, OrderByDirection } from "@/routes/applications";

type ApplicationStatus = components["schemas"]["ApplicationStatus"];

export function useApplications(params?: {
  statusFilter?: ApplicationStatus | null;
  orderByColumn?: OrderByColumn;
  orderByDirection?: OrderByDirection;
}) {
  const queryClient = useQueryClient();
  const { isAuthenticated, createAuthHeader } = useAuth();

  const queryConfig = useMemo(
    () => ({
      params: {
        query: {
          status: params?.statusFilter,
          order_by_column: params?.orderByColumn,
          order_by_direction: params?.orderByDirection,
        },
      },
      headers: createAuthHeader(),
    }),
    [
      params?.statusFilter,
      params?.orderByColumn,
      params?.orderByDirection,
      createAuthHeader,
    ],
  );

  const applications = apiClient.useQuery(
    "get",
    "/api/applications",
    queryConfig,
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
