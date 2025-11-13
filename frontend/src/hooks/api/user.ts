import { apiClient } from "common/api/api";

export function useCreateUser() {
  return apiClient.useMutation("post", "/api/register", {
    retry: 3,
  });
}
