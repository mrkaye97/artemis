import { useInfiniteQuery } from "@tanstack/react-query";
import { useLocation } from "@tanstack/react-router";
import { apiClient, fetchClient } from "common/api/api";
import { useCleanPostingData } from "common/api/postings";
import { useAuth } from "hooks/auth/auth";
import { paths } from "types/schema";

type Omit<T, K extends keyof T> = Pick<T, Exclude<keyof T, K>>;
type DistributeOmit<T, K extends PropertyKey> = T extends unknown
  ? K extends keyof T
    ? Omit<T, K>
    : T
  : never;

type PostingBodies = DistributeOmit<
  paths["/api/postings"]["get"]["parameters"]["query"],
  "skip"
>;

export const infinitePostingsQueryKey = "get_postings";

export function useInfinitePostings({
  body,
  enabled,
}: {
  body: PostingBodies;
  enabled: boolean;
}) {
  const { createAuthHeader, isAuthenticated } = useAuth();
  const header = isAuthenticated ? createAuthHeader() : undefined;
  const { pathname } = useLocation();

  const queryResult = useInfiniteQuery({
    queryKey: [infinitePostingsQueryKey, { ...body }],
    queryFn: async ({ pageParam = 0 }: { pageParam?: number }) => {
      const response = await fetchClient.GET("/api/postings", {
        params: {
          query: {
            ...body,
            skip: pageParam,
          },
        },
        headers: header,
      });

      return response.data;
    },
    retry: 3,
    initialPageParam: 0,
    getNextPageParam: (lastPage, allPages) => {
      if (!lastPage) {
        return undefined;
      }

      return lastPage.postings.length === body.limit
        ? allPages.length * body.limit
        : undefined;
    },
    enabled: enabled && (isAuthenticated || pathname.startsWith("/companies/")),
  });

  const { postings, postingCount } = useCleanPostingData(queryResult.data);

  return {
    ...queryResult,
    data: {
      postings,
      postingCount,
    },
  };
}

export function usePosting(postingId: string) {
  const { createAuthHeader, isAuthenticated } = useAuth();
  const header = isAuthenticated ? createAuthHeader() : undefined;

  const { data, isLoading, isError } = apiClient.useQuery(
    "get",
    "/api/postings/{id}",
    {
      params: {
        path: {
          id: postingId,
        },
      },
      headers: header,
    },
    {
      throwOnError: true,
    },
  );

  return { data, isLoading, isError };
}
