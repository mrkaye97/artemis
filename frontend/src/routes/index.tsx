import { createFileRoute } from "@tanstack/react-router";
import {
  infinitePostingsQueryKey,
  useInfinitePostings,
} from "hooks/api/postings";
import { useEffect } from "react";
import { JobsPage, JobsPageLoadingState } from "components/jobs/jobPage";
import { usePostingView } from "hooks/postings/view";
import { useQueryClient } from "@tanstack/react-query";
import Layout from "components/layouts/layout";

function Jobs() {
  const queryClient = useQueryClient();

  const { status, since } = usePostingView();

  const {
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage: isPostingsFetchingNextPage,
    isLoading: isPostingsLoading,
    isFetching: isPostingsFetching,
    data,
  } = useInfinitePostings({
    body: {
      query_type: "matched",
      limit: 50,
      include: status,
      since,
    },
    enabled: true,
  });

  useEffect(() => {
    queryClient.invalidateQueries({
      queryKey: [infinitePostingsQueryKey],
    });
  }, [queryClient]);

  const isLoading = isPostingsLoading;

  if (isLoading) {
    return <JobsPageLoadingState />;
  }

  return (
    <JobsPage
      showAdditionalMetadata={true}
      postings={data.postings}
      postingCount={data.postingCount}
      fetchNextPage={fetchNextPage}
      hasMore={
        isPostingsLoading ||
        isPostingsFetchingNextPage ||
        isPostingsFetching ||
        hasNextPage
      }
    />
  );
}

function IndexPage() {
  return (
    <Layout>
      <Jobs />
    </Layout>
  );
}

export const Route = createFileRoute("/")({
  component: IndexPage,
});
